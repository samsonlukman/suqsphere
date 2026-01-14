# Upload Instructions for Celery Service Files

## Option 1: Manual SCP Commands (PowerShell or Command Prompt)

Run these commands **from your local machine** (Windows):

```powershell
# Navigate to the config directory first
cd C:\tinktechy\suqsphere\suqsphere-backend\config

# Upload each file (replace path/to/ with actual path to your .pem file)
scp -i "C:\path\to\Tamedo@697.pem" celery-worker.service ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
scp -i "C:\path\to\Tamedo@697.pem" celery-beat.service ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
scp -i "C:\path\to\Tamedo@697.pem" setup-celery.sh ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
```

**Important**: Replace `C:\path\to\Tamedo@697.pem` with the actual path to your PEM key file.

### Find Your PEM File Path

The PEM file is usually in:
- `C:\Users\HP\Downloads\Tamedo@697.pem`
- `C:\Users\HP\Desktop\Tamedo@697.pem`
- Or wherever you saved it

## Option 2: Using WSL or Git Bash

If you have WSL or Git Bash installed, you can use bash:

```bash
cd /mnt/c/tinktechy/suqsphere/suqsphere-backend/config

scp -i "/mnt/c/path/to/Tamedo@697.pem" celery-worker.service ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
scp -i "/mnt/c/path/to/Tamedo@697.pem" celery-beat.service ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
scp -i "/mnt/c/path/to/Tamedo@697.pem" setup-celery.sh ubuntu@13.60.34.232:~/suqsphere/suqsphere-backend/config/
```

## Option 3: Using WinSCP or FileZilla (GUI)

1. Download WinSCP or FileZilla
2. Connect to your EC2 instance:
   - Host: `13.60.34.232`
   - Username: `ubuntu`
   - Key file: `Tamedo@697.pem` (private key)
   - Protocol: SFTP
3. Navigate to: `/home/ubuntu/suqsphere/suqsphere-backend/config/`
4. Upload the three files:
   - `celery-worker.service`
   - `celery-beat.service`
   - `setup-celery.sh`

## After Uploading

Once files are uploaded, SSH into your EC2 instance and run:

```bash
ssh -i Tamedo@697.pem ubuntu@13.60.34.232

# Then on EC2:
cd ~/suqsphere/suqsphere-backend
chmod +x config/setup-celery.sh
sudo ./config/setup-celery.sh
```

## Troubleshooting

### "Permission denied (publickey)" error
- Make sure the PEM file path is correct
- Check that the PEM file has correct permissions (in WSL/Git Bash: `chmod 400 Tamedo@697.pem`)

### "scp: command not found" (Windows)
- Use PowerShell or install Git Bash
- Or use WinSCP/FileZilla GUI tool
- Or use WSL (Windows Subsystem for Linux)

### File paths with spaces
- Wrap paths in quotes: `scp -i "C:\path with spaces\Tamedo@697.pem" ...`

