#!/bin/bash
# Setup script for Celery services on EC2
# Run this script on your EC2 instance after uploading the service files

set -e

echo "🔧 Setting up Celery services for SuqSphere..."

# Check if running as root or with sudo
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run this script with sudo"
    exit 1
fi

# Get the project directory (adjust if different)
PROJECT_DIR="/home/ubuntu/suqsphere/suqsphere-backend"
SERVICE_DIR="/etc/systemd/system"

# Check if project directory exists
if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ Project directory not found: $PROJECT_DIR"
    echo "Please update PROJECT_DIR in this script to match your setup"
    exit 1
fi

# Copy service files to systemd
echo "📋 Copying service files..."
cp "$PROJECT_DIR/config/celery-worker.service" "$SERVICE_DIR/"
cp "$PROJECT_DIR/config/celery-beat.service" "$SERVICE_DIR/"

# Reload systemd
echo "🔄 Reloading systemd daemon..."
systemctl daemon-reload

# Enable services to start on boot
echo "✅ Enabling services to start on boot..."
systemctl enable celery-worker.service
systemctl enable celery-beat.service

# Start services
echo "🚀 Starting Celery services..."
systemctl start celery-worker.service
systemctl start celery-beat.service

# Check status
echo ""
echo "📊 Checking service status..."
echo ""
systemctl status celery-worker.service --no-pager -l
echo ""
systemctl status celery-beat.service --no-pager -l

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

