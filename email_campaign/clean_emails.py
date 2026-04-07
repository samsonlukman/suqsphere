#!/usr/bin/env python3
"""
Clean emails.csv:
  - drop rows without '@'
  - drop rows containing 'example' (case-insensitive)
  - dedupe (case-insensitive, keep first casing)
  - optional: only keep addresses ending in .com (--require-com)

Default: does NOT require .com (all valid TLDs kept).
"""
import argparse
import csv
import os

INPUT_CSV = "emails.csv"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--require-com",
        action="store_true",
        help="Only keep addresses whose local part+domain ends with .com",
    )
    args = ap.parse_args()

    path = os.path.join(os.path.dirname(__file__), INPUT_CSV)
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)

    start = 0
    if rows and rows[0] and rows[0][0].strip().lower() == "email":
        start = 1

    seen = set()
    cleaned = []
    for row in rows[start:]:
        if not row:
            continue
        e = row[0].strip()
        el = e.lower()
        if "@" not in e:
            continue
        if "example" in el:
            continue
        if args.require_com and not el.endswith(".com"):
            continue
        if el in seen:
            continue
        seen.add(el)
        cleaned.append(e)

    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["email"])
        for e in cleaned:
            w.writerow([e])

    print(
        f"Wrote {len(cleaned)} emails to {INPUT_CSV} "
        f"(require .com: {args.require_com})"
    )


if __name__ == "__main__":
    main()
