"""Embedly payout helpers: bank list cache and destination account resolution."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from django.core.cache import cache

from network.embedly_payout_client import (
    EmbedlyPayoutAPIError,
    EmbedlyPayoutClient,
    parse_name_enquiry_account_name,
)
from network.ng_nuban import embedly_bank_passes_nuban

BANKS_CACHE_KEY = "embedly_payout_banks_v1"
BANKS_TTL = 3600
_MAX_PROBE_BANKS = 36
_MAX_WORKERS = 8


def get_cached_banks_list() -> list[dict[str, str]]:
    cached = cache.get(BANKS_CACHE_KEY)
    if isinstance(cached, list) and cached:
        return cached
    try:
        banks = EmbedlyPayoutClient().get_banks()
    except EmbedlyPayoutAPIError:
        return []
    if banks:
        cache.set(BANKS_CACHE_KEY, banks, BANKS_TTL)
    return banks


def _probe_banks_for_account(banks: list[dict[str, str]], account_10: str) -> list[dict[str, str]]:
    """Pick a bounded set of Embedly banks to try name-enquiry against."""
    nuban_hits = [b for b in banks if embedly_bank_passes_nuban(account_10, b["bankcode"])]
    if nuban_hits:
        return nuban_hits[:_MAX_PROBE_BANKS]

    # Fallback: major NIP codes are usually 6 digits starting with 0000xx.
    major = [
        b
        for b in banks
        if len(b["bankcode"]) == 6 and str(b["bankcode"]).startswith("0000")
    ]
    if major:
        return major[:_MAX_PROBE_BANKS]
    return banks[:_MAX_PROBE_BANKS]


def _try_name_enquiry(bank: dict[str, str], account_10: str) -> dict[str, Any] | None:
    try:
        client = EmbedlyPayoutClient()
        raw = client.name_enquiry(bank["bankcode"], account_10)
        name, _bc = parse_name_enquiry_account_name(raw)
        if not name:
            return None
        return {
            "bank_code": bank["bankcode"],
            "bank_name": bank["bankname"],
            "account_name": name,
        }
    except EmbedlyPayoutAPIError:
        return None


def resolve_destination_account(account_number: str) -> dict[str, Any]:
    """
    After the user enters a 10-digit account number, run bounded parallel name enquiries.

    Returns ``matches`` (possibly empty), ``manual_pick_required``, and ``probe_count``.
    """
    acct = "".join(c for c in account_number if c.isdigit())
    if len(acct) != 10:
        return {
            "matches": [],
            "manual_pick_required": True,
            "detail": "account_number must be exactly 10 digits.",
        }

    banks = get_cached_banks_list()
    if not banks:
        return {
            "matches": [],
            "manual_pick_required": True,
            "warning": "Could not load bank list from Embedly. Pick a bank manually.",
        }

    probe = _probe_banks_for_account(banks, acct)
    matches: list[dict[str, Any]] = []
    seen: set[str] = set()

    with ThreadPoolExecutor(max_workers=_MAX_WORKERS) as ex:
        fut_map = {ex.submit(_try_name_enquiry, b, acct): b for b in probe}
        for fut in as_completed(fut_map):
            row = fut.result()
            if not row:
                continue
            key = row["bank_code"]
            if key in seen:
                continue
            seen.add(key)
            matches.append(row)

    matches.sort(key=lambda x: (x.get("bank_name") or "").lower())
    return {
        "matches": matches,
        "manual_pick_required": len(matches) == 0,
        "probe_count": len(probe),
    }


def verify_destination_account(bank_code: str, account_number: str) -> dict[str, Any]:
    """Single-bank name enquiry (manual bank selection path)."""
    acct = "".join(c for c in account_number if c.isdigit())
    if len(acct) != 10:
        return {"ok": False, "detail": "account_number must be exactly 10 digits.", "account_name": ""}
    bc = str(bank_code or "").strip()
    if not bc:
        return {"ok": False, "detail": "destination_bank_code is required.", "account_name": ""}
    try:
        raw = EmbedlyPayoutClient().name_enquiry(bc, acct)
        name, _ = parse_name_enquiry_account_name(raw)
    except EmbedlyPayoutAPIError as e:
        return {"ok": False, "detail": str(e), "account_name": ""}
    if not name:
        return {
            "ok": False,
            "detail": "Name enquiry did not return an account name for this bank.",
            "account_name": "",
        }
    return {"ok": True, "account_name": name, "bank_code": bc}
