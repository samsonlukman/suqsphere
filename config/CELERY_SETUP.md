# Celery Setup Guide for EC2

This guide will help you set up Celery Worker and Celery Beat services on your EC2 instance.

---

## ⚠️ "Unit celery-worker.service not found"

That error means the service files were **never installed** on this machine. You must **install** them once (copy into systemd, enable, start). After that, `restart` will work.

### First-time install (run these on EC2 via SSH)

```bash
cd /home/ubuntu/suqsphere/suqsphere-backend

# 1. Copy unit files into systemd (required once)
sudo cp config/celery-worker.service /etc/systemd/system/
sudo cp config/celery-beat.service   /etc/systemd/system/

# 2. Reload systemd so it sees the new units
sudo systemctl daemon-reload

# 3. Enable so they start on boot
sudo systemctl enable celery-worker.service
sudo systemctl enable celery-beat.service

# 4. Start the services
sudo systemctl start celery-worker.service
sudo systemctl start celery-beat.service

# 5. Check they are running
sudo systemctl status celery-worker.service
sudo systemctl status celery-beat.service
```

After this, `sudo systemctl restart celery-worker` and `sudo systemctl restart celery-beat` will work.

---

## Prerequisites

1. Redis must be installed and running:
   ```bash
   sudo systemctl status redis
   ```

2. Python virtual environment must be activated and Celery must be installed:
   ```bash
   cd /home/ubuntu/suqsphere/suqsphere-backend
   source venv/bin/activate
   pip install celery django-celery-results
   ```

## Setup Steps

### 1. Update Service Files (if needed)

Edit the service files in `config/` directory if your paths are different:
- `celery-worker.service`
- `celery-beat.service`

Update these paths if needed:
- `WorkingDirectory`: Should point to your project directory
- `User` and `Group`: Should match your EC2 user (usually `ubuntu`)
- `ExecStart` paths: Should point to your venv's celery binary

### 2. Upload Files to EC2

Upload these files to your EC2 instance:
```bash
scp -i your-key.pem config/celery-worker.service ubuntu@your-ec2-ip:~/suqsphere/suqsphere-backend/config/
scp -i your-key.pem config/celery-beat.service ubuntu@your-ec2-ip:~/suqsphere/suqsphere-backend/config/
scp -i your-key.pem config/setup-celery.sh ubuntu@your-ec2-ip:~/suqsphere/suqsphere-backend/config/
```

### 3. Run Setup Script on EC2

SSH into your EC2 instance and run:
```bash
cd /home/ubuntu/suqsphere/suqsphere-backend
chmod +x config/setup-celery.sh
sudo ./config/setup-celery.sh
```

### 4. Manual Setup (Alternative)

If you prefer to set up manually:

```bash
# 1. Copy service files
sudo cp config/celery-worker.service /etc/systemd/system/
sudo cp config/celery-beat.service /etc/systemd/system/

# 2. Reload systemd
sudo systemctl daemon-reload

# 3. Enable services
sudo systemctl enable celery-worker.service
sudo systemctl enable celery-beat.service

# 4. Start services
sudo systemctl start celery-worker.service
sudo systemctl start celery-beat.service
```

## Verify Services are Running

```bash
# Check worker status
sudo systemctl status celery-worker

# Check beat status
sudo systemctl status celery-beat

# Check if Redis is running
sudo systemctl status redis
```

## Useful Commands

### Start/Stop/Restart Services
```bash
sudo systemctl start celery-worker
sudo systemctl start celery-beat
sudo systemctl stop celery-worker
sudo systemctl stop celery-beat
sudo systemctl restart celery-worker
sudo systemctl restart celery-beat
```

### View Logs
```bash
# View worker logs
sudo journalctl -u celery-worker -f

# View beat logs
sudo journalctl -u celery-beat -f

# View last 100 lines
sudo journalctl -u celery-worker -n 100
sudo journalctl -u celery-beat -n 100
```

### Check if Tasks are Running
```bash
# Check active tasks
cd /home/ubuntu/suqsphere/suqsphere-backend
source venv/bin/activate
celery -A project4 inspect active

# Check scheduled tasks
celery -A project4 inspect scheduled

# Check registered tasks
celery -A project4 inspect registered
```

## Troubleshooting

### Service Won't Start
1. Check the service status: `sudo systemctl status celery-worker`
2. Check logs: `sudo journalctl -u celery-worker -n 50`
3. Verify Redis is running: `sudo systemctl status redis`
4. Verify paths in service files are correct
5. Check file permissions: `ls -la /home/ubuntu/suqsphere/suqsphere-backend/venv/bin/celery`

### Tasks Not Running
1. Verify Celery Beat is running: `sudo systemctl status celery-beat`
2. Check beat logs for errors
3. Verify task is registered: `celery -A project4 inspect registered | grep send_ai`
4. Check Django settings for CELERY_BEAT_SCHEDULE

### Redis Connection Issues
1. Check Redis is running: `redis-cli ping` (should return "PONG")
2. Check Redis port: `netstat -tulpn | grep 6379`
3. Verify CELERY_BROKER_URL in settings.py

## Scheduled Tasks

- **Daily AI Motivation Notifications**: Runs at 9:00 AM daily
- **Market Update Notifications**: Runs at 12:00 PM daily

These schedules are configured in `project4/settings.py` under `CELERY_BEAT_SCHEDULE`.

