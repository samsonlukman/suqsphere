# PowerShell script to upload Celery service files to EC2
# Run this from: C:\tinktechy\suqsphere\suqsphere-backend\config\

$KEY_FILE = "C:\path\to\Tamedo@697.pem"  # Update this path!
$EC2_USER = "ubuntu"
$EC2_IP = "13.60.34.232"
$REMOTE_PATH = "~/suqsphere/suqsphere-backend/config/"

# Files to upload
$FILES = @(
    "celery-worker.service",
    "celery-beat.service",
    "setup-celery.sh"
)

Write-Host "📤 Uploading Celery service files to EC2..." -ForegroundColor Cyan

foreach ($file in $FILES) {
    if (Test-Path $file) {
        Write-Host "Uploading $file..." -ForegroundColor Yellow
        scp -i $KEY_FILE $file ${EC2_USER}@${EC2_IP}:${REMOTE_PATH}
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ $file uploaded successfully" -ForegroundColor Green
        } else {
            Write-Host "❌ Failed to upload $file" -ForegroundColor Red
        }
    } else {
        Write-Host "❌ File not found: $file" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "✅ Upload complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. SSH into your EC2 instance:" -ForegroundColor White
Write-Host "   ssh -i Tamedo@697.pem ubuntu@13.60.34.232" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Run the setup script:" -ForegroundColor White
Write-Host "   cd ~/suqsphere/suqsphere-backend" -ForegroundColor Gray
Write-Host "   chmod +x config/setup-celery.sh" -ForegroundColor Gray
Write-Host "   sudo ./config/setup-celery.sh" -ForegroundColor Gray

