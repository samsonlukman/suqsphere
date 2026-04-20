"""
Send Ileya waitlist SMS from `ileya_names_phones.csv`.

Providers:
- Termii (preferred for Nigeria): set TERMII_API_KEY
- Textbelt (fallback): set TEXTBELT_KEY (free route not available for Nigeria)

Usage:
  python email_campaign/send_ileya_sms.py
  python email_campaign/send_ileya_sms.py --provider termii --limit 5 --confirm
  python email_campaign/send_ileya_sms.py --phone 07015779491 --name Samson --confirm
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen


SCRIPT_DIR = Path(__file__).resolve().parent
SMS_FILE = SCRIPT_DIR / "ileya_names_phones.csv"
RESULTS_FILE = SCRIPT_DIR / "ileya_sms_results.csv"
TEXTBELT_URL = "https://textbelt.com/text"
TEXTBELT_KEY = os.environ.get("TEXTBELT_KEY", "textbelt").strip() or "textbelt"
TERMII_URL = "https://v3.api.termii.com/api/sms/send"
TERMII_API_KEY = os.environ.get("TERMII_API_KEY", "").strip()
TERMII_SENDER_ID = os.environ.get("TERMII_SENDER_ID", "SuqSphere").strip() or "SuqSphere"


def normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not digits:
        return ""
    if digits.startswith("234"):
        digits = digits[-10:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    elif len(digits) > 10:
        digits = digits[-10:]
    return f"+234{digits}" if len(digits) == 10 else ""


def load_contacts(path: Path) -> List[Dict[str, str]]:
    contacts: List[Dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "full_name" not in reader.fieldnames or "phone_number" not in reader.fieldnames:
            raise ValueError("CSV must have headers: full_name,phone_number")
        for row in reader:
            name = (row.get("full_name") or "").strip()
            raw_phone = (row.get("phone_number") or "").strip()
            phone = normalize_phone(raw_phone)
            if not name or not phone:
                continue
            contacts.append({"full_name": name, "phone_number": phone, "raw_phone": raw_phone})
    return contacts


def build_message(name: str) -> str:
    first = name.split()[0] if name else "Customer"
    return (
        f"Dear {first}, Ileya purchase starts first week of May. Early buy = better ram/cow price. "
        "Ram from N150,000 (+N20,000 care/logistics). Cow from N400,000 (+N70,000 transport/logistics). "
        "Free eligible food delivery. Pay: OPay 7015779491 or Jaiz 0004170895 (Samson Lukman). "
        "Send receipt on WhatsApp: 07015779491."
    )


def send_textbelt(phone: str, message: str) -> Dict[str, object]:
    payload = urlencode({"phone": phone, "message": message, "key": TEXTBELT_KEY}).encode("utf-8")
    req = Request(TEXTBELT_URL, data=payload, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_termii(phone: str, message: str, sender_id: str) -> Dict[str, object]:
    payload = {
        "api_key": TERMII_API_KEY,
        "to": phone,
        "from": sender_id,
        "sms": message,
        "type": "plain",
        "channel": "generic",
    }
    data = json.dumps(payload).encode("utf-8")
    req = Request(TERMII_URL, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(body)
            data["http_status"] = err.code
            return data
        except Exception:
            return {"success": False, "http_status": err.code, "error": body}


def write_results(rows: List[Dict[str, str]]) -> None:
    with RESULTS_FILE.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["full_name", "raw_phone", "phone_number", "status", "error", "text_id"])
        for r in rows:
            w.writerow(
                [
                    r.get("full_name", ""),
                    r.get("raw_phone", ""),
                    r.get("phone_number", ""),
                    r.get("status", ""),
                    r.get("error", ""),
                    r.get("text_id", ""),
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Send Ileya SMS to all waitlist phone numbers.")
    parser.add_argument(
        "--provider",
        choices=["auto", "termii", "textbelt"],
        default="auto",
        help="SMS provider (default: auto => termii if TERMII_API_KEY is set, else textbelt).",
    )
    parser.add_argument("--sender", default=TERMII_SENDER_ID, help="Sender ID for Termii.")
    parser.add_argument("--limit", type=int, default=0, help="Optional max contacts to process.")
    parser.add_argument("--phone", default="", help="Optional one-off phone override (e.g. 07015779491).")
    parser.add_argument("--name", default="Customer", help="Name to use with --phone override.")
    parser.add_argument("--confirm", action="store_true", help="Actually send SMS. Default is dry-run.")
    args = parser.parse_args()

    if (args.phone or "").strip():
        phone = normalize_phone(args.phone)
        if not phone:
            raise SystemExit("Invalid --phone value. Use a valid Nigerian number.")
        contacts = [{"full_name": args.name, "phone_number": phone, "raw_phone": args.phone}]
    else:
        contacts = load_contacts(SMS_FILE)
        if args.limit > 0:
            contacts = contacts[: args.limit]

    if args.provider == "auto":
        provider = "termii" if TERMII_API_KEY else "textbelt"
    else:
        provider = args.provider

    if provider == "termii" and not TERMII_API_KEY:
        raise SystemExit("TERMII_API_KEY is not set. Export it before using --provider termii.")

    print(f"Loaded contacts: {len(contacts)}")
    if provider == "termii":
        print(f"Provider: Termii (sender: {args.sender})")
    else:
        print(f"Provider: Textbelt (key: {'textbelt/free' if TEXTBELT_KEY == 'textbelt' else 'custom'})")

    if not args.confirm:
        print("DRY RUN (no SMS sent).")
        print("Sample message:")
        print(build_message(contacts[0]["full_name"]) if contacts else "(no contacts)")
        print(f"Run with --confirm to send. Results will be saved to {RESULTS_FILE}")
        return

    results: List[Dict[str, str]] = []
    sent = 0
    failed = 0
    for c in contacts:
        msg = build_message(c["full_name"])
        row = dict(c)
        try:
            if provider == "termii":
                res = send_termii(c["phone_number"], msg, args.sender)
                # Termii returns message / code fields and accepted statuses.
                msg_text = str(res.get("message", "")).lower()
                ok = str(res.get("code", "")) == "ok" or "success" in msg_text
                row["text_id"] = str(
                    res.get("message_id")
                    or res.get("sms_id")
                    or (res.get("data") or [{}])[0].get("message_id", "")
                    if isinstance(res.get("data"), list)
                    else ""
                )
                row["error"] = "" if ok else json.dumps(res)
            else:
                res = send_textbelt(c["phone_number"], msg)
                ok = bool(res.get("success"))
                row["error"] = str(res.get("error", ""))
                row["text_id"] = str(res.get("textId", ""))
            row["status"] = "sent" if ok else "failed"
            if ok:
                sent += 1
            else:
                failed += 1
        except Exception as exc:  # network/provider failures
            row["status"] = "failed"
            row["error"] = str(exc)
            row["text_id"] = ""
            failed += 1
        results.append(row)

    write_results(results)
    print(f"Done. Sent: {sent}, Failed: {failed}")
    print(f"Saved: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
