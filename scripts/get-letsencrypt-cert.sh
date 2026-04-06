#!/bin/bash
# Get Let's Encrypt certificate for suqsphere.com and www.suqsphere.com.
# Requires: port 80 open in EC2 security group (inbound TCP 80 from 0.0.0.0/0).
# Email lucassamson24@gmail.com is used for expiry/terms from Let's Encrypt.
#
# On server (after opening port 80):
#   sudo /usr/local/bin/suqsphere-get-cert.sh
# Or copy this script to server and run:
#   sudo certbot certonly --webroot -w /var/www/certbot -d suqsphere.com -d www.suqsphere.com \
#     --email lucassamson24@gmail.com --agree-tos --no-eff-email --non-interactive
set -e
certbot certonly --webroot -w /var/www/certbot -d suqsphere.com -d www.suqsphere.com \
  --email lucassamson24@gmail.com --agree-tos --no-eff-email --non-interactive
echo "Cert obtained. Now run: sudo suqsphere-enable-https.sh (or enable-https.sh on server)"
