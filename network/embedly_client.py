"""
HTTP client for Embedly WaaS (staging / production).

API hosts default to waas-staging / waas-prod. The merchant dashboard
(https://merchant-waas-dashboard.embedly.ng/) is separate; override the API host with
EMBEDLY_WAAS_API_HOST if Embedly instructs otherwise.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import Any, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# Embedly entity ids (currency, country, etc.) are UUID strings; ``NGN`` is a shortName, not an id.
_EMBEDLY_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def _is_embedly_uuid(value: str) -> bool:
    v = (value or "").strip()
    return bool(v and _EMBEDLY_UUID_RE.match(v))


STAGING_HOST = "https://waas-staging.embedly.ng"
PRODUCTION_HOST = "https://waas-prod.embedly.ng"


def _resolve_waas_host(use_staging: bool) -> str:
    custom = (getattr(settings, "EMBEDLY_WAAS_API_HOST", None) or "").strip().rstrip("/")
    if custom:
        return custom
    return STAGING_HOST if use_staging else PRODUCTION_HOST


class EmbedlyAPIError(Exception):
    def __init__(self, message: str, *, status_code: Optional[int] = None, payload: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class EmbedlyClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        organization_id: Optional[str] = None,
        use_staging: Optional[bool] = None,
    ):
        self.api_key = (api_key if api_key is not None else getattr(settings, "EMBEDLY_API_KEY", "") or "").strip()
        self.organization_id = (
            organization_id if organization_id is not None else getattr(settings, "EMBEDLY_ORGANIZATION_ID", "") or ""
        ).strip()
        if use_staging is None:
            # Default False: production WaaS unless settings or caller opt into staging.
            use_staging = bool(getattr(settings, "EMBEDLY_USE_STAGING", False))
        self.use_staging = use_staging
        self.host = _resolve_waas_host(use_staging)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def _request(self, method: str, url: str, *, json_body: Any = None, timeout: int = 60) -> requests.Response:
        try:
            if json_body is not None:
                resp = self.session.request(method, url, json=json_body, timeout=timeout)
            else:
                resp = self.session.request(method, url, timeout=timeout)
        except requests.RequestException as e:
            raise EmbedlyAPIError(str(e), status_code=None, payload=None) from e
        return resp

    def _json_or_text(self, resp: requests.Response) -> Any:
        try:
            return resp.json()
        except ValueError:
            return resp.text

    def get_ngn_currency_id(self) -> str:
        override = (getattr(settings, "EMBEDLY_NGN_CURRENCY_ID", "") or "").strip()
        if override and _is_embedly_uuid(override):
            return override
        url = f"{self.host}/api/v1/utilities/currencies/get"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"currencies/get HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or not data.get("success"):
            raise EmbedlyAPIError(f"currencies/get failed: {data!r}", status_code=resp.status_code, payload=data)
        rows = data.get("data") or []
        for row in rows:
            if (row.get("shortName") or "").upper() == "NGN":
                cid = row.get("id")
                if cid:
                    return str(cid)
        raise EmbedlyAPIError("NGN currency not found in Embedly response", payload=data)

    def get_nigeria_country_id(self) -> str:
        override = (getattr(settings, "EMBEDLY_NIGERIA_COUNTRY_ID", "") or "").strip()
        if override:
            return override
        url = f"{self.host}/api/v1/utilities/countries/get"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"countries/get HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or not data.get("success"):
            raise EmbedlyAPIError(f"countries/get failed: {data!r}", status_code=resp.status_code, payload=data)
        for row in data.get("data") or []:
            if (row.get("countryCodeTwo") or "").upper() == "NG" or (row.get("name") or "") == "Nigeria":
                cid = row.get("id")
                if cid:
                    return str(cid)
        raise EmbedlyAPIError("Nigeria not found in Embedly countries list", payload=data)

    def get_individual_customer_type_id(self) -> str:
        override = (getattr(settings, "EMBEDLY_INDIVIDUAL_CUSTOMER_TYPE_ID", "") or "").strip()
        if override:
            return override
        url = f"{self.host}/api/v1/customers/types/all"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"customers/types/all HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or not data.get("success"):
            raise EmbedlyAPIError(f"customers/types/all failed: {data!r}", status_code=resp.status_code, payload=data)
        for row in data.get("data") or []:
            if (row.get("name") or "").lower() == "individual":
                tid = row.get("id")
                if tid:
                    return str(tid)
        raise EmbedlyAPIError("Individual customer type not found", payload=data)

    def create_individual_customer_v2(self, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.host}/WaasCore/api/v2/customers/add"
        resp = self._request("POST", url, json_body=body)
        data = self._json_or_text(resp)
        if isinstance(data, dict):
            if data.get("status") == 201 and data.get("data") and data["data"].get("id"):
                return data["data"]
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=data.get("status") or resp.status_code, payload=data)
        raise EmbedlyAPIError(f"Unexpected customer create response: {data!r}", status_code=resp.status_code, payload=data)

    def list_customers_page(self, page: int = 1, page_size: int = 100) -> list[dict[str, Any]]:
        url = f"{self.host}/WaasCore/api/v2/customers/get/all?page={page}&pageSize={page_size}"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"customers/get/all HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or not data.get("success"):
            raise EmbedlyAPIError(f"customers/get/all failed: {data!r}", status_code=resp.status_code, payload=data)
        return list(data.get("data") or [])

    def find_customer_row_by_email(self, email: str, *, max_pages: int = 8) -> Optional[dict[str, Any]]:
        target = (email or "").strip().lower()
        if not target:
            return None
        for page in range(1, max_pages + 1):
            rows = self.list_customers_page(page=page, page_size=100)
            if not rows:
                break
            for row in rows:
                em = (row.get("emailAddress") or "").strip().lower()
                if em == target:
                    return row if isinstance(row, dict) else None
        return None

    def find_customer_id_by_email(self, email: str, *, max_pages: int = 8) -> Optional[str]:
        row = self.find_customer_row_by_email(email, max_pages=max_pages)
        if not row:
            return None
        cid = row.get("id")
        return str(cid) if cid else None

    def find_customer_row_by_id(self, customer_id: str, *, max_pages: int = 8) -> Optional[dict[str, Any]]:
        cid = (customer_id or "").strip()
        if not cid:
            return None
        for page in range(1, max_pages + 1):
            rows = self.list_customers_page(page=page, page_size=100)
            if not rows:
                break
            for row in rows:
                if str(row.get("id") or "") == cid:
                    return row if isinstance(row, dict) else None
        return None

    def get_customer_by_id_v1(self, customer_id: str) -> dict[str, Any]:
        """
        GET /api/v1/customers/get/id/{customerId}

        Uses the same host and ``x-api-key`` as other WaaS calls (production when ``EMBEDLY_USE_STAGING`` is false).
        Response shape: ``{"data": {...}, "status": 200, "message": ""}``.
        """
        cid = (customer_id or "").strip()
        if not cid:
            raise EmbedlyAPIError("customer_id is required", status_code=400)
        url = f"{self.host}/api/v1/customers/get/id/{cid}"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"customers/get/id HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict):
            raise EmbedlyAPIError(f"customers/get/id unexpected body: {data!r}", payload=data)
        inner = data.get("data")
        if isinstance(inner, dict) and inner.get("id"):
            return inner
        st = data.get("status")
        if st is not None and int(st) >= 400:
            msg = (data.get("message") or json.dumps(data))[:2000]
            raise EmbedlyAPIError(msg, status_code=int(st), payload=data)
        if data.get("success") is False:
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code, payload=data)
        raise EmbedlyAPIError(f"customers/get/id missing data: {data!r}", status_code=resp.status_code, payload=data)

    def patch_update_customer_name_v1(self, customer_id: str, nk: dict[str, Any]) -> dict[str, Any]:
        """
        Align an existing individual customer's profile fields with app KYC (Embedly PATCH updatename).

        There is no public merchant API to delete a customer; this is the supported way to fix
        name/DOB/address drift before BVN verification when the same email already exists on Embedly.
        """
        org = self.organization_id
        if not org:
            raise EmbedlyAPIError("EMBEDLY_ORGANIZATION_ID is not set", status_code=500)
        cid = (customer_id or "").strip()
        if not cid:
            raise EmbedlyAPIError("customer_id is required", status_code=400)
        city = (nk.get("city_for_embedly") or nk.get("city") or "")[:80]
        body: dict[str, Any] = {
            "organizationId": org,
            "firstName": (nk.get("firstName") or "")[:80],
            "middleName": (nk.get("middleName") or "NMN")[:80],
            "lastName": (nk.get("lastName") or "")[:80],
            "dob": (nk.get("dob") or "")[:32],
            "city": city,
            "address": (nk.get("address") or "")[:250],
            "occupation": (nk.get("occupation") or "")[:80],
            "gender": (nk.get("gender") or "Male")[:20],
            "bvnVerified": False,
            "ninVerified": False,
            "bvn": (nk.get("bvn") or "")[:16],
            "nin": "",
        }
        url = f"{self.host}/api/v1/customers/customer/{cid}/updatename"
        resp = self._request("PATCH", url, json_body=body)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"customers/updatename HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if isinstance(data, dict) and data.get("success") is False:
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code or 400, payload=data)
        return data if isinstance(data, dict) else {}

    def submit_premium_kyc_bvn(self, customer_id: str, bvn: str) -> dict[str, Any]:
        url = f"{self.host}/api/v1/customers/kyc/premium-kyc"
        resp = self._request("POST", url, json_body={"customerId": customer_id, "bvn": bvn})
        data = self._json_or_text(resp)
        if not isinstance(data, dict):
            raise EmbedlyAPIError(f"BVN KYC unexpected response: {data!r}", status_code=resp.status_code, payload=data)
        if not data.get("success"):
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code, payload=data)
        return data.get("data") or {}

    def create_wallet(self, customer_id: str, currency_id: str, name: str = "") -> dict[str, Any]:
        url = f"{self.host}/api/v1/wallets/add"
        payload: dict[str, Any] = {"customerId": customer_id, "currencyId": currency_id}
        if name:
            payload["name"] = name
        resp = self._request("POST", url, json_body=payload)
        data = self._json_or_text(resp)
        if not isinstance(data, dict):
            raise EmbedlyAPIError(f"Unexpected wallet response: {data!r}", status_code=resp.status_code, payload=data)
        if data.get("walletId"):
            return data
        inner = data.get("data")
        if isinstance(inner, dict):
            wid = inner.get("walletId") or inner.get("id")
            if wid:
                out = {
                    "walletId": str(wid),
                    "virtualAccount": inner.get("virtualAccount"),
                    "message": data.get("message"),
                }
                if inner.get("mobNum") is not None:
                    out["mobNum"] = inner.get("mobNum")
                return out
        if data.get("success") is False or str(data.get("code", "00")) not in ("00", "0", ""):
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code, payload=data)
        raise EmbedlyAPIError(f"Wallet create missing walletId: {data!r}", status_code=resp.status_code, payload=data)

    def list_wallets_for_customer(self, customer_id: str) -> list[dict[str, Any]]:
        url = f"{self.host}/WaasCore/api/v1/wallets/get/list/{customer_id}"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"wallets/list HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict) or not data.get("success"):
            raise EmbedlyAPIError(f"wallets/list failed: {data!r}", status_code=resp.status_code, payload=data)
        return list(data.get("data") or [])

    def wallet_to_wallet_transfer_v2(self, body: dict[str, Any]) -> dict[str, Any]:
        """
        PUT /api/v1/wallets/wallet/transaction/v2/wallet-to-wallet

        Uses the same WaaS host as other calls (``waas-prod`` when not staging).
        Body keys (Embedly): fromAccount, toAccount, amount, transactionReference, remarks.
        """
        url = f"{self.host}/api/v1/wallets/wallet/transaction/v2/wallet-to-wallet"
        resp = self._request("PUT", url, json_body=body)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"wallet-to-wallet HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if isinstance(data, dict) and data.get("success") is False:
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code or 400, payload=data)
        return data if isinstance(data, dict) else {"data": data}

    def get_wallet_history_by_account(
        self,
        *,
        account_number: str,
        from_dt: Optional[datetime] = None,
        to_dt: Optional[datetime] = None,
        page_number: int = 1,
        page_size: int = 100,
    ) -> dict[str, Any]:
        """
        GET wallet history by account number and time range.
        Docs: Embedly "Get Wallet History by Account Number".
        """
        acct = "".join(c for c in str(account_number or "") if c.isdigit())
        if len(acct) != 10:
            raise EmbedlyAPIError("account_number must be exactly 10 digits", status_code=400)
        # Wallet history MUST use production host (ignore staging / custom host for this endpoint).
        base = f"{PRODUCTION_HOST}/api/v1/wallets/account-number/history"
        q = [f"AccountNumber={acct}", f"PageNumber={max(1, int(page_number))}", f"PageSize={max(1, int(page_size))}"]
        # Partner currently validates date-only format: yyyy-MM-dd (despite some docs showing date-time).
        if from_dt is None or to_dt is None:
            raise EmbedlyAPIError("From and To are required for wallet history.", status_code=400)
        q.append(f"From={from_dt.strftime('%Y-%m-%d')}")
        q.append(f"To={to_dt.strftime('%Y-%m-%d')}")
        url = f"{base}?{'&'.join(q)}"
        resp = self._request("GET", url)
        data = self._json_or_text(resp)
        if resp.status_code >= 400:
            raise EmbedlyAPIError(
                f"wallet history HTTP {resp.status_code}: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if not isinstance(data, dict):
            raise EmbedlyAPIError(
                f"wallet history unexpected body: {data!r}",
                status_code=resp.status_code,
                payload=data,
            )
        if data.get("success") is False:
            msg = data.get("message") or json.dumps(data)
            raise EmbedlyAPIError(msg, status_code=resp.status_code or 400, payload=data)
        return data
