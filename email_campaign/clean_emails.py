import csv
import re
import dns.resolver

INPUT_FILE = "emails.csv"
OUTPUT_FILE = "clean_emails.csv"
DNS_TIMEOUT = 3  # seconds

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def has_mx_record(domain):
    try:
        resolver = dns.resolver.Resolver()
        resolver.lifetime = DNS_TIMEOUT
        resolver.resolve(domain, "MX")
        return True
    except Exception:
        return False

clean_emails = []

with open(INPUT_FILE, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)

    for row in reader:
        # 🔒 skip empty rows
        if not row:
            continue

        email = row[0].strip()

        # 🔒 skip empty email cells
        if not email:
            continue

        # 🔒 syntax check
        if not EMAIL_REGEX.match(email):
            continue

        domain = email.split("@", 1)[1]

        # 🔒 MX check (fast + timeout)
        if has_mx_record(domain):
            clean_emails.append(email)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["email"])
    for email in clean_emails:
        writer.writerow([email])

print(f"✅ Done. {len(clean_emails)} clean emails saved to {OUTPUT_FILE}")
