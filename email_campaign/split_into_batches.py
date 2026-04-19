import csv
import os
import math

_BASE = os.path.dirname(os.path.abspath(__file__))
INPUT_CSV = os.path.join(_BASE, "emails.csv")
OUTPUT_DIR = os.path.join(_BASE, "batches")
BATCH_SIZE = 50

os.makedirs(OUTPUT_DIR, exist_ok=True)

emails = []

with open(INPUT_CSV, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    rows = list(reader)

    # Detect header
    if rows and "@" not in rows[0][0]:
        rows = rows[1:]

    for row in rows:
        if row and "@" in row[0]:
            emails.append(row[0].strip())

total_batches = math.ceil(len(emails) / BATCH_SIZE)

for i in range(total_batches):
    batch_emails = emails[i * BATCH_SIZE:(i + 1) * BATCH_SIZE]
    batch_file = os.path.join(OUTPUT_DIR, f"batch_{i + 1}.csv")

    with open(batch_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["email"])
        for email in batch_emails:
            writer.writerow([email])

print(f"Done. Created {total_batches} batches.")
