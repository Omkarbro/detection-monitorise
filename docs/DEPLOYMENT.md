# Deployment Guide - Detection & Monitoring System

## Table of Contents
1. [System Requirements](#system-requirements)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Deployment Scenarios](#deployment-scenarios)
5. [Docker Deployment](#docker-deployment)
6. [Performance Tuning](#performance-tuning)
7. [Monitoring & Maintenance](#monitoring--maintenance)
8. [Troubleshooting](#troubleshooting)

---

## System Requirements

### Hardware Requirements

#### Minimum (Single Camera, Low Resolution)
- **CPU**: Intel i5 or equivalent
- **RAM**: 8 GB
- **Storage**: 256 GB SSD
- **GPU**: Optional (NVIDIA GTX 1050 Ti or better)

#### Recommended (Multi-Camera, 4K)
- **CPU**: Intel i7/i9 or Xeon (8+ cores)
- **RAM**: 32-64 GB
- **Storage**: 2-4 TB NAS/SSD
- **GPU**: NVIDIA A100/A6000 (40GB VRAM for multi-stream)

#### Enterprise (Dedicated Server)
- **CPU**: Dual Xeon Gold 6248 (56 cores)
- **RAM**: 256 GB
- **Storage**: High-speed storage array (10TB+)
- **GPU**: Multiple NVIDIA A100 with NVLink
- **Network**: 10 Gbps dedicated connection

### Software Requirements

- **OS**: Ubuntu 20.04 LTS, CentOS 8, or Windows Server 2019+
- **Python**: 3.8 or 3.9
- **CUDA**: 11.x (for GPU acceleration)
- **cuDNN**: 8.x
- **Docker**: 20.x (for containerized deployment)

---

## Installation

### Step 1: Environment Setup

#### On Ubuntu/Debian:
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3.9 python3-pip python3-venv git -y

# Install CUDA (if GPU available)
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2004/x86_64/cuda-ubuntu2004.pin
sudo mv cuda-ubuntu2004.pin /etc/apt/preferences.d/cuda-repository-pin-1804
sudo apt-key adv --fetch-keys https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2004/x86_64/7fa2af80.pub
sudo apt-add-repository "deb https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2004/x86_64/ /"
sudo apt update && sudo apt install cuda-toolkit-11-6 -y
```

#### On Windows:
```powershell
# Install Python 3.9 from python.org
# Install CUDA Toolkit from NVIDIA
# Add Python to PATH

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 2: Clone and Setup

```bash
# Clone repository
git clone https://github.com/your-org/detection-monitoring.git
cd Detection&monitorize

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Verify CUDA (if available)
python -c "import torch; print(torch.cuda.is_available())"
```

### Step 3: Configure System

```bash
# Copy and edit configuration
cp config/system_config.json config/system_config.prod.json
nano config/system_config.prod.json  # Edit with your settings

# Create database
python src/database/db_manager.py
```

---

## Configuration

### 1. Camera Configuration

Edit `config/system_config.json`:

```json
"cameras": [
  {
    "camera_id": "camera_01",
    "name": "Main Entrance",
    "stream_url": "rtsp://user:pass@192.168.1.100:554/stream",
    "fps": 30,
    "resolution_width": 1920,
    "resolution_height": 1080
  }
]
```

### 2. Zone Configuration

```json
"zones": [
  {
    "zone_id": "zone_restricted",
    "camera_id": "camera_01",
    "name": "Executive Area",
    "is_restricted": true,
    "coordinates": [[100, 100], [500, 100], [500, 400], [100, 400]]
  }
]
```

### 3. Alert Configuration

```json
"alerts": {
  "deduplication_window_sec": 60,
  "escalation_enabled": true,
  "max_alerts_per_minute": 100
}
```

### 4. Notification Setup

#### Email Configuration:
```json
"notifications": {
  "email": {
    "enabled": true,
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "from": "alerts@company.com",
    "recipients": ["security@company.com"]
  }
}
```

#### SMS (Twilio) Configuration:
```bash
# Install Twilio SDK
pip install twilio

# Set environment variables
export TWILIO_ACCOUNT_SID="your_account_sid"
export TWILIO_AUTH_TOKEN="your_auth_token"
export TWILIO_PHONE_NUMBER="+1234567890"
```

#### Webhook Configuration:
```json
"notifications": {
  "webhook": {
    "enabled": true,
    "endpoints": ["https://api.company.com/alerts"],
    "retry_attempts": 3
  }
}
```

---

## Deployment Scenarios

### Scenario 1: Single Camera, Local Server

```bash
# Start system
python src/main_system.py

# Run with systemd
sudo systemctl start detection-monitoring
```

**systemd Service File** (`/etc/systemd/system/detection-monitoring.service`):
```ini
[Unit]
Description=Detection & Monitoring System
After=network.target

[Service]
Type=simple
User=detection
WorkingDirectory=/opt/detection-monitoring
ExecStart=/opt/detection-monitoring/venv/bin/python src/main_system.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Scenario 2: Multi-Camera, Central Server

```bash
# Load balance across multiple GPU servers
python src/distributed_system.py --config config/distributed.json

# Use with load balancer (HAProxy/Nginx)
# Configure sticky sessions for tracking continuity
```

### Scenario 3: Cloud Deployment (AWS/GCP/Azure)

**AWS EC2 with GPU:**
```bash
# Launch g4dn.xlarge instance
# Connect and install

ssh -i key.pem ubuntu@instance_ip

# Setup
git clone https://github.com/your-org/detection-monitoring.git
cd Detection&monitorize
bash scripts/install_aws.sh

# Start
systemctl start detection-monitoring
```

---

## Docker Deployment

### Dockerfile

```dockerfile
FROM nvidia/cuda:11.6.2-cudnn8-runtime-ubuntu20.04

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y \
    python3.9 python3-pip git \
    && rm -rf /var/lib/apt/lists/*

# Copy project
COPY . /app

# Install Python packages
RUN pip install -r requirements.txt

# Expose ports
EXPOSE 8000 8001

# Run system
CMD ["python", "src/main_system.py"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  detection-system:
    build: .
    container_name: detection-monitoring
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
      - detection_db:/app/data
    ports:
      - "8000:8000"
    environment:
      - CUDA_VISIBLE_DEVICES=0
      - LOG_LEVEL=INFO
    restart: always
    networks:
      - monitoring

  database:
    image: mysql:8.0
    container_name: detection_db
    environment:
      MYSQL_ROOT_PASSWORD: detection_password
      MYSQL_DATABASE: detection
    volumes:
      - db_data:/var/lib/mysql
    networks:
      - monitoring

  dashboard:
    image: grafana/grafana:latest
    container_name: detection_dashboard
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: admin
    volumes:
      - grafana_data:/var/lib/grafana
    networks:
      - monitoring

volumes:
  detection_db:
  db_data:
  grafana_data:

networks:
  monitoring:
    driver: bridge
```

**Deploy:**
```bash
docker-compose up -d
```

---

## Performance Tuning

### 1. GPU Optimization

```python
# In config
"detection": {
  "gpu_acceleration": true,
  "gpu_memory_fraction": 0.8,
  "batch_size": 4
}

# Explicit GPU selection
import os
os.environ['CUDA_VISIBLE_DEVICES'] = '0,1'  # Use GPUs 0 and 1
```

### 2. CPU Optimization

```bash
# Set CPU affinity
taskset -c 0-15 python src/main_system.py  # Use cores 0-15

# Set priority
nice -n -10 python src/main_system.py  # Higher priority
```

### 3. Memory Optimization

```python
# Reduce batch size for limited memory
"detection": {
  "batch_size": 2,
  "frame_skip": 2  # Process every 2nd frame
}

# Enable memory mapping for large databases
"database": {
  "use_memory_mapped_io": true
}
```

### 4. Network Optimization

```python
# Compress video streams
"camera_input": {
  "compression": "h264",
  "bitrate": "4000k"
}

# Batch alert notifications
"notifications": {
  "batch_alerts": true,
  "batch_window_sec": 5
}
```

---

## Monitoring & Maintenance

### 1. Health Monitoring

```python
# Add health check endpoint
from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/health')
def health():
    status = system.get_system_status()
    return jsonify(status)
```

### 2. Logging

```python
import logging
from pythonjsonlogger import jsonlogger

logger = logging.getLogger()
handler = logging.FileHandler('system.log')
formatter = jsonlogger.JsonFormatter()
handler.setFormatter(formatter)
logger.addHandler(handler)
```

### 3. Database Maintenance

```bash
# Backup database daily
0 2 * * * sqlite3 detection_monitoring.db ".backup 'backup_$(date +%Y%m%d).db'"

# Cleanup old data (keep last 30 days)
0 3 * * * python -c "from src.database.db_manager import DatabaseManager; \
    DatabaseManager().cleanup_old_data(30)"
```

### 4. System Metrics

```python
# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge

alerts_total = Counter('alerts_total', 'Total alerts generated')
detection_duration = Histogram('detection_duration_seconds', 'Detection time')
active_objects = Gauge('active_objects', 'Number of active tracked objects')
```

---

## Troubleshooting

### Issue 1: GPU Not Detected

```bash
# Check CUDA availability
python -c "import torch; print(torch.cuda.is_available())"

# Check device
nvidia-smi

# Fix: Install CUDA and cuDNN
# https://docs.nvidia.com/cuda/cuda-installation-guide-linux/
```

### Issue 2: Memory Issues

```bash
# Monitor memory
watch -n 1 'free -h'
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,nounits -l 1

# Solutions:
# - Reduce batch_size
# - Enable frame skipping
# - Use fp16 precision
```

### Issue 3: Low Detection Accuracy

```bash
# Check:
# 1. Camera resolution vs model input
# 2. Lighting conditions
# 3. Model confidence threshold
# 4. Frame rate vs detection latency

# Debug:
python -c "
from src.detection.detector import ObjectDetector
det = ObjectDetector()
# Test with sample image
import cv2
frame = cv2.imread('test_image.jpg')
detections = det.detect(frame)
print(f'Found {len(detections)} objects')
"
```

### Issue 4: Database Growing Too Fast

```bash
# Check size
du -sh detection_monitoring.db

# Compress
sqlite3 detection_monitoring.db "VACUUM;"

# Archive old data
python -c "
from src.database.db_manager import DatabaseManager
db = DatabaseManager()
db.cleanup_old_data(days=30)
"
```

---

## Backup & Recovery

### Backup Strategy

```bash
# Daily database backup
0 2 * * * /opt/detection-monitoring/scripts/backup.sh

# Backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
sqlite3 /opt/detection-monitoring/detection_monitoring.db \
  ".backup '/backup/detection_${DATE}.db'"
```

### Recovery

```bash
# Restore from backup
sqlite3 detection_monitoring.db ".restore /backup/detection_20260518.db"
```

---

## Security Hardening

### 1. Access Control

```bash
# Restrict file permissions
chmod 600 config/system_config.json
chmod 700 src/

# Create dedicated user
useradd -s /bin/bash detection
chown -R detection:detection /opt/detection-monitoring
```

### 2. Firewall Configuration

```bash
# Allow only necessary ports
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 8000/tcp  # API
sudo ufw allow 3000/tcp  # Dashboard
sudo ufw default deny incoming
```

### 3. Encryption

```python
# Enable database encryption (SQLCipher)
"database": {
  "encryption": true,
  "encryption_key": "your-secure-key"
}
```

---

## Production Checklist

- [ ] Configuration reviewed and customized
- [ ] All cameras tested and connected
- [ ] GPU/accelerator verified working
- [ ] Database backup strategy configured
- [ ] Notifications tested (email, SMS, webhooks)
- [ ] Monitoring and logging configured
- [ ] SSL/TLS certificates installed
- [ ] Firewall rules configured
- [ ] High availability setup (if needed)
- [ ] Load testing completed
- [ ] Disaster recovery plan documented
- [ ] Team training completed

---

For additional support, contact your system administrator or refer to the main [README.md](../README.md).
