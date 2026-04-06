# HTTPS / Let's Encrypt setup for suqsphere.com

Email used for Let's Encrypt (expiry, terms): **lucassamson24@gmail.com**

## Option A: Open port 80 (recommended)

1. **EC2 Security Group** – Inbound rules: allow **TCP 80** and **TCP 443** from `0.0.0.0/0` (or your desired range).

2. **On the server** (e.g. `ssh -i Tamedo@697.pem ubuntu@YOUR_SERVER_IP`):
   ```bash
   sudo /usr/local/bin/suqsphere-get-cert.sh
   sudo /usr/local/bin/suqsphere-enable-https.sh
   ```

3. After that, the site will serve over HTTPS and HTTP will redirect to HTTPS.

## Option B: DNS challenge (if you can't open port 80)

1. On the server, run:
   ```bash
   sudo certbot certonly --manual --preferred-challenges dns -d suqsphere.com -d www.suqsphere.com \
     --email lucassamson24@gmail.com --agree-tos --no-eff-email
   ```

2. Certbot will show **two TXT records**. Add them at your DNS provider:
   - `_acme-challenge.suqsphere.com` → (first value)
   - `_acme-challenge.www.suqsphere.com` → (second value)

3. Wait a few minutes for DNS to propagate, then press Enter when prompted (for each record).

4. After the certificate is issued:
   ```bash
   sudo /usr/local/bin/suqsphere-enable-https.sh
   ```

## Scripts on server

- **suqsphere-get-cert.sh** – Runs certbot (webroot). Requires port 80 open.
- **suqsphere-enable-https.sh** – Applies nginx SSL config and turns on Django `SECURE_SSL_REDIRECT`. Run only after the certificate exists.

Renewal is automatic via `certbot renew` (cron/systemd timer on Ubuntu).
