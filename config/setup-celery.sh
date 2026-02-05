#!/bin/bash
# Setup script for Celery services on EC2
# Run this script on your EC2 instance:  cd /home/ubuntu/suqsphere/suqsphere-backend && sudo ./config/setup-celery.sh
# Fixes "Unit celery-worker.service not found" by installing the unit files for the first time.

set -e

echo "🔧 Setting up Celery services for SuqSphere..."

# Get the project directory (script lives in config/, so project root is parent of config)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
SERVICE_DIR="/etc/systemd/system"

# If run with sudo, we might be in a different cwd; prefer PROJECT_DIR from script location
if [ ! -d "$PROJECT_DIR/config" ]; then
    PROJECT_DIR="/home/ubuntu/suqsphere/suqsphere-backend"
fi

if [ ! -f "$PROJECT_DIR/config/celery-worker.service" ]; then
    echo "❌ Service files not found in $PROJECT_DIR/config/"
    echo "   Run this script from the backend repo that contains config/celery-worker.service"
    exit 1
fi

# Copy service files to systemd (must use sudo if not root)
echo "📋 Copying service files to $SERVICE_DIR..."
sudo cp "$PROJECT_DIR/config/celery-worker.service" "$SERVICE_DIR/"
sudo cp "$PROJECT_DIR/config/celery-beat.service" "$SERVICE_DIR/"

# Reload systemd so it sees the new units
echo "🔄 Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable services to start on boot
echo "✅ Enabling services to start on boot..."
sudo systemctl enable celery-worker.service
sudo systemctl enable celery-beat.service

# Start services
echo "🚀 Starting Celery services..."
sudo systemctl start celery-worker.service
sudo systemctl start celery-beat.service

# Check status
echo ""
echo "📊 Checking service status..."
echo ""
sudo systemctl status celery-worker.service --no-pager -l
echo ""
sudo systemctl status celery-beat.service --no-pager -l

echo ""
echo "✅ Celery setup complete!"
echo ""
echo "Useful commands:"
echo "  sudo systemctl status celery-worker    # Check worker status"
echo "  sudo systemctl status celery-beat      # Check beat status"
echo "  sudo systemctl restart celery-worker   # Restart worker"
echo "  sudo systemctl restart celery-beat     # Restart beat"
echo "  sudo systemctl stop celery-worker      # Stop worker"
echo "  sudo systemctl stop celery-beat        # Stop beat"
echo "  sudo journalctl -u celery-worker -f    # View worker logs"
echo "  sudo journalctl -u celery-beat -f      # View beat logs"

