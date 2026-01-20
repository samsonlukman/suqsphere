# SuqSphere Email Campaign Scripts

These scripts help you:

1) Split a CSV of emails into **batches of 100** (`batch_001.csv`, `batch_002.csv`, …)
2) Send a **branded HTML** email to a specific batch using your existing Django SMTP settings from `project4/settings.py`.

## Requirements

- Run from `suqsphere-backend/`
- Python environment where Django is installed (same env you run `manage.py` with)

## 1) Split CSV into 100-email batches

From `suqsphere-backend/`:

```bash
python email_campaign/split_into_batches.py --input path/to/emails.csv
```

Optional flags:

- `--column email` (name of the column to read; default tries to auto-detect)
- `--batch-size 100`
- `--out email_campaign/out`

Output:

- `email_campaign/out/batches/batch_001.csv` (header `email`)
- `email_campaign/out/batches/batch_002.csv`
- ...
- `email_campaign/out/manifest.json` (counts, invalids, duplicates removed)

## 2) Send an email to a chosen batch

Dry-run (prints what would be sent, does NOT send):

```bash
python email_campaign/send_batch.py --batch 1 --subject "Join conversations on SuqSphere"
```

Actually send (requires `--confirm`):

```bash
python email_campaign/send_batch.py --batch 1 --subject "Join conversations on SuqSphere" --confirm
```

Notes:

- Uses Django SMTP settings from `project4.settings` (no extra config needed).
- Sends **one email** with recipients in **BCC** (so users don’t see each other’s emails).
- Batch files are expected at `email_campaign/out/batches/batch_###.csv`.
- If `email_campaign/logo.png` exists, it will be embedded at the top of the email automatically.
- Includes a “Reinstall from Google Play” button using: `https://play.google.com/store/apps/details?id=com.app.suqsphere`

