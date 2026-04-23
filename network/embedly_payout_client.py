"""
Embedly Payout API (separate host from WaaS).

Docs: https://developer.embedly.ng/api-reference/payout
Production base: https://payout-prod.embedly.ng/
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class EmbedlyPayoutAPIError(Exception):
    def __init__(self, message: str, *, status_code: Optional[int] = None, payload: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


def _payout_base_url() -> str:
    custom = (getattr(settings, "EMBEDLY_PAYOUT_API_BASE", None) or "").strip().rstrip("/")
    if custom:
        return custom
    # Live payouts default to production. Override with EMBEDLY_PAYOUT_API_BASE for staging.
    return "https://payout-prod.embedly.ng"


def _payout_api_key() -> str:
    k = (getattr(settings, "EMBEDLY_PAYOUT_API_KEY", None) or "").strip()
    if k:
        return k
    return (getattr(settings, "EMBEDLY_API_KEY", "") or "").strip()


def parse_get_banks_response(payload: Any) -> list[dict[str, str]]:
    """Normalize Embedly ``GET /api/Payout/banks`` JSON to ``[{bankcode, bankname}, ...]``."""
    if not isinstance(payload, dict) or payload.get("succeeded") is not True:
        return []
    rows = payload.get("data")
    if not isinstance(rows, list):
        return []
    out: list[dict[str, str]] = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        code = str(r.get("bankcode") or r.get("bankCode") or "").strip()
        name = str(r.get("bankname") or r.get("bankName") or "").strip()
        if code:
            out.append({"bankcode": code, "bankname": name})
    return out


def parse_name_enquiry_account_name(payload: Any) -> tuple[str, str]:
    """
    Return ``(account_name, destination_bank_code)`` from a name-enquiry response.
    Handles nested shapes returned by Embedly.
    """
    if not isinstance(payload, dict) or payload.get("succeeded") is not True:
        return "", ""
    d = payload.get("data")
    inner: dict | None = None
    if isinstance(d, dict):
        if isinstance(d.get("data"), dict):
            inner = d["data"]
        elif d.get("accountName") or d.get("AccountName"):
            inner = d
    if not isinstance(inner, dict):
        return "", ""
    name = str(inner.get("accountName") or inner.get("AccountName") or "").strip()
    bc = str(inner.get("destinationBankCode") or inner.get("DestinationBankCode") or "").strip()
    return name, bc


def parse_initiate_transaction_reference(payload: Any) -> str:
    """Embedly inter-bank transfer returns ``data`` as a string transaction reference."""
    if not isinstance(payload, dict) or payload.get("succeeded") is not True:
        return ""
    d = payload.get("data")
    if isinstance(d, str):
        return d.strip()
    if isinstance(d, dict):
        for k in ("transactionRef", "transactionReference", "reference", "paymentReference"):
            v = d.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    return ""


class EmbedlyPayoutClient:
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = (api_key if api_key is not None else _payout_api_key()).strip()
        self.base = (base_url if base_url is not None else _payout_base_url()).strip().rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def get_banks(self) -> list[dict[str, str]]:
        if not self.api_key:
            raise EmbedlyPayoutAPIError("EMBEDLY_PAYOUT_API_KEY or EMBEDLY_API_KEY is not set", status_code=503)
        url = f"{self.base}/api/Payout/banks"
        try:
            resp = self.session.get(url, timeout=60)
        except requests.RequestException as e:
            raise EmbedlyPayoutAPIError(str(e), status_code=None, payload=None) from e
        try:
            data = resp.json()
        except ValueError:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            raise EmbedlyPayoutAPIError(
                f"Payout banks HTTP {resp.status_code}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or data.get("succeeded") is not True:
            raise EmbedlyPayoutAPIError(
                str((data or {}).get("message") or "Could not retrieve banks list"),
                status_code=resp.status_code,
                payload=data if isinstance(data, dict) else {},
            )
        return parse_get_banks_response(data)

    def name_enquiry(self, bank_code: str, account_number: str) -> dict[str, Any]:
        if not self.api_key:
            raise EmbedlyPayoutAPIError("EMBEDLY_PAYOUT_API_KEY or EMBEDLY_API_KEY is not set", status_code=503)
        acct = "".join(c for c in account_number if c.isdigit())
        body = {"bankCode": str(bank_code).strip(), "accountNumber": acct}
        url = f"{self.base}/api/Payout/name-enquiry"
        try:
            resp = self.session.post(url, json=body, timeout=45)
        except requests.RequestException as e:
            raise EmbedlyPayoutAPIError(str(e), status_code=None, payload=None) from e
        try:
            data = resp.json()
        except ValueError:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            raise EmbedlyPayoutAPIError(
                f"Payout name-enquiry HTTP {resp.status_code}",
                status_code=resp.status_code,
                payload=data,
            )
        return data if isinstance(data, dict) else {"data": data}

    def transfer_status(self, transaction_ref: str) -> dict[str, Any]:
        if not self.api_key:
            raise EmbedlyPayoutAPIError("EMBEDLY_PAYOUT_API_KEY or EMBEDLY_API_KEY is not set", status_code=503)
        ref = str(transaction_ref or "").strip().strip("/")
        if not ref:
            raise EmbedlyPayoutAPIError("transaction_ref is required", status_code=400)
        url = f"{self.base}/api/Payout/status/{ref}"
        try:
            resp = self.session.get(url, timeout=45)
        except requests.RequestException as e:
            raise EmbedlyPayoutAPIError(str(e), status_code=None, payload=None) from e
        try:
            data = resp.json()
        except ValueError:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            raise EmbedlyPayoutAPIError(
                f"Payout status HTTP {resp.status_code}",
                status_code=resp.status_code,
                payload=data,
            )
        return data if isinstance(data, dict) else {"data": data}

    def inter_bank_transfer(self, body: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise EmbedlyPayoutAPIError("EMBEDLY_PAYOUT_API_KEY or EMBEDLY_API_KEY is not set", status_code=503)
        url = f"{self.base}/api/Payout/inter-bank-transfer"
        try:
            resp = self.session.post(url, json=body, timeout=90)
        except requests.RequestException as e:
            raise EmbedlyPayoutAPIError(str(e), status_code=None, payload=None) from e
        try:
            data = resp.json()
        except ValueError:
            data = {"raw": resp.text}
        if resp.status_code >= 400:
            msg = f"Payout HTTP {resp.status_code}"
            if isinstance(data, dict):
                extra = (
                    data.get("message")
                    or data.get("Message")
                    or data.get("title")
                    or data.get("detail")
                )
                if extra:
                    msg = f"{msg}: {extra}"
                errs = data.get("errors") or data.get("validationErrors") or data.get("error")
                if errs and not extra:
                    msg = f"{msg}: {errs!s}"[:2000]
            _resp_preview = (
                json.dumps(data, default=str) if isinstance(data, dict) else (resp.text or "")[:8000]
            )
            logger.error(
                "Embedly inter-bank-transfer HTTP %s url=%s request_body=%s response=%s",
                resp.status_code,
                url,
                json.dumps(body, default=str),
                _resp_preview,
            )
            raise EmbedlyPayoutAPIError(
                msg,
                status_code=resp.status_code,
                payload=data,
            )
        if isinstance(data, dict) and data.get("succeeded") is False:
            msg = str(data.get("message") or json.dumps(data))[:2000]
            logger.error(
                "Embedly inter-bank-transfer declined: url=%s request_body=%s response=%s",
                url,
                json.dumps(body, default=str),
                json.dumps(data, default=str)[:8000],
            )
            raise EmbedlyPayoutAPIError(msg, status_code=resp.status_code, payload=data)
        return data if isinstance(data, dict) else {"data": data}
