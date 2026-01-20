import argparse
import csv
import re
from pathlib import Path
from typing import List, Set


EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)


def extract_emails(raw_text: str) -> List[str]:
    # Extract emails from any format (comma-separated, spaced, newlines, etc.)
    found = EMAIL_RE.findall(raw_text or "")
    # Normalize + de-dup preserving order
    seen: Set[str] = set()
    out: List[str] = []
    for e in found:
        e2 = e.strip().lower()
        if not e2 or e2 in seen:
            continue
        seen.add(e2)
        out.append(e2)
    return out


def write_email_csv(path: Path, emails: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["email"])
        for e in emails:
            writer.writerow([e])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalize an emails file into a clean CSV with header 'email' and one email per row."
    )
    parser.add_argument("--input", required=True, help="Path to the emails file (csv/txt).")
    parser.add_argument(
        "--output",
        default=None,
        help="Output CSV path. If omitted, overwrites the input file in-place.",
    )
    args = parser.parse_args()

    in_path = Path(args.input).expanduser().resolve()
    if not in_path.exists():
        raise SystemExit(f"Input file not found: {in_path}")

    out_path = Path(args.output).expanduser().resolve() if args.output else in_path

    raw = in_path.read_text(encoding="utf-8-sig", errors="ignore")
    emails = extract_emails(raw)
    if not emails:
        raise SystemExit("No emails detected in input file.")

    write_email_csv(out_path, emails)
    print("Cleaned emails CSV written.")
    print(f"- Output: {out_path}")
    print(f"- Emails: {len(emails)}")


if __name__ == "__main__":
    main()

