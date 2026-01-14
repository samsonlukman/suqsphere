#!/bin/bash
# Bash script to upload Celery service files to EC2 (for WSL or Git Bash)
# Run this from: /mnt/c/tinktechy/suqsphere/suqsphere-backend/config/ (in WSL)
# Or from: C:\tinktechy\suqsphere\suqsphere-backend\config\ (in Git Bash)

KEY_FILE="C:/path/to/Tamedo@697.pem"  # Update this path!
EC2_USER="ubuntu"
EC2_IP="13.60.34.232"
REMOTE_PATH="~/suqsphere/suqsphere-backend/config/"

echo "📤 Uploading Celery service files to EC2..."

# Upload files
for file in celery-worker.service celery-beat.service setup-celery.sh; do
    if [ -f "$file" ]; then
        echo "Uploading $file..."
        scp -i "$KEY_FILE" "$file" "${EC2_USER}@${EC2_IP}:${REMOTE_PATH}"
        if [ $? -eq 0 ]; then
            echo "✅ $file uploaded successfully"
        else
            echo "❌ Failed to upload $file"
        fi
    else
        echo "❌ File not found: $file"
    fi
done

echo ""
echo "✅ Upload complete!"
echo ""
echo "Next steps:"
echo "1. SSH into your EC2 instance:"
echo "   ssh -i Tamedo@697.pem ubuntu@13.60.34.232"
echo ""
echo "2. Run the setup script:"
echo "   cd ~/suqsphere/suqsphere-backend"
echo "   chmod +x config/setup-celery.sh"
echo "   sudo ./config/setup-celery.sh"

