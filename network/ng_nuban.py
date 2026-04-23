"""NUBAN (Nigeria Uniform Bank Account Number) check-digit validation (3-digit institution code)."""
from __future__ import annotations

_WEIGHTS = (3, 7, 3, 7, 3, 7, 3, 7, 3, 7, 3, 7)


def nuban_check_digit(bank_code_three: str, serial_nine: str) -> int | None:
    """Return the 10th NUBAN check digit, or None if inputs are invalid."""
    b = "".join(c for c in bank_code_three if c.isdigit())
    s = "".join(c for c in serial_nine if c.isdigit())
    if len(b) != 3 or len(s) != 9:
        return None
    crypt = b + s
    total = sum(int(crypt[i]) * _WEIGHTS[i] for i in range(12))
    return (10 - (total % 10)) % 10


def nuban_is_valid(account_number: str, bank_code_three: str) -> bool:
    """True if 10-digit account validates for the given 3-digit CBN institution code."""
    acct = "".join(c for c in account_number if c.isdigit())
    if len(acct) != 10:
        return False
    cd = nuban_check_digit(bank_code_three, acct[:9])
    if cd is None:
        return False
    return int(acct[9]) == cd


def nuban_candidate_three_digit_codes_for_embedly_bank(embedly_bank_code: str) -> frozenset[str]:
    """
    Derive possible 3-digit NUBAN institution codes from an Embedly / NIP 6-digit (or longer) bank code.

    Embedly returns values like ``000014`` (Access). The classic NUBAN institution code may differ
    (e.g. ``044``); we return a small set of candidates so callers can test ``nuban_is_valid``.
    """
    raw = "".join(c for c in (embedly_bank_code or "") if c.isdigit())
    if not raw:
        return frozenset()
    out: set[str] = set()
    if len(raw) >= 3:
        out.add(raw[-3:].zfill(3)[-3:])
        out.add(raw[:3])
        stripped = raw.lstrip("0") or "0"
        if len(stripped) >= 3:
            out.add(stripped[:3].zfill(3)[-3:])
        if len(raw) >= 6:
            out.add(raw[3:6])
    return frozenset(x for x in out if len(x) == 3 and x.isdigit())


def embedly_bank_passes_nuban(account_number: str, embedly_bank_code: str) -> bool:
    """True if the account could be a valid NUBAN for this Embedly bank code (heuristic)."""
    for d3 in nuban_candidate_three_digit_codes_for_embedly_bank(embedly_bank_code):
        if nuban_is_valid(account_number, d3):
            return True
    return False
