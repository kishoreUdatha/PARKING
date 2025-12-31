# Deployment Guide - Smart Parking Management System

## Table of Contents
1. [Quick Start with Docker](#quick-start-with-docker)
2. [Manual Deployment](#manual-deployment)
3. [Production Deployment](#production-deployment)
4. [Configuration](#configuration)
5. [Troubleshooting](#troubleshooting)

## Quick Start with Docker

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+
- 8GB RAM recommended
- GPU (optional, for faster CV processing)

### Step 1: Clone and Setup
```bash
cd PARKING
chmod +x setup.sh
./setup.sh
```

### Step 2: Configure Environment Variables

Edit `backend/.env`:
```env
RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret
JWT_SECRET=your_super_secret_key_here
```

Edit `cv-service/.env` (if needed):
```env
MODEL_DEVICE=cpu  # or 'cuda' if GPU available
DEMO_MODE=true    # Set to false for production
```

### Step 3: Launch the System
```bash
docker-compose up --build
```

Wait for all services to start (typically 2-3 minutes on first run).

### Step 4: Access the Application
- **Frontend**: http://localhost:3000
- **Admin Dashboard**: http://localhost:3000/admin
- **User Dashboard**: http://localhost:3000/user
- **Backend API**: http://localhost:5000
- **CV Service**: http://localhost:8000

## Manual Deployment

### Backend Setup
```bash
cd backend
npm install
cp .env.example .env
# Edit .env with your configuration
npm start
```

### CV Service Setup
```bash
cd cv-service
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python download_weights.py
cp .env.example .env
# Edit .env
python main.py
```

### Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env
# Edit .env
npm run dev
```

### Database Setup
```bash
# Install MongoDB
# Ubuntu/Debian
sudo apt-get install mongodb

# Start MongoDB
sudo systemctl start mongod

# Install Redis
sudo apt-get install redis-server
sudo systemctl start redis
```

## Production Deployment

### Option 1: Docker Swarm (Recommended for Multi-Node)

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.prod.yml parking-system

# Scale services
docker service scale parking-system_cv-service=3
```

### Option 2: Kubernetes

```bash
# Apply Kubernetes manifests (create these based on docker-compose.yml)
kubectl apply -f k8s/

# Check status
kubectl get pods -n parking-system
```

### Option 3: Cloud Platforms

#### AWS Deployment
1. **ECS/Fargate**: Use docker-compose.yml with ECS CLI
2. **MongoDB**: Use MongoDB Atlas
3. **Redis**: Use ElastiCache
4. **Load Balancer**: Application Load Balancer
5. **Storage**: S3 for images/receipts

```bash
# Install ECS CLI
ecs-cli compose --file docker-compose.yml up

# Configure auto-scaling
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --scalable-dimension ecs:service:DesiredCount \
  --resource-id service/parking-cluster/backend \
  --min-capacity 2 \
  --max-capacity 10
```

#### Google Cloud Platform
1. **Cloud Run**: Deploy each service separately
2. **MongoDB**: Use MongoDB Atlas or Cloud SQL
3. **Redis**: Use Memorystore
4. **Load Balancer**: Cloud Load Balancing

```bash
# Deploy backend
gcloud run deploy parking-backend \
  --source ./backend \
  --platform managed \
  --region us-central1

# Deploy CV service
gcloud run deploy parking-cv \
  --source ./cv-service \
  --platform managed \
  --region us-central1
```

#### Azure Deployment
1. **Container Instances**: For services
2. **Cosmos DB**: MongoDB API
3. **Azure Cache**: For Redis
4. **App Gateway**: Load balancing

## Configuration

### Camera Configuration

Edit `config/cameras.json`:
```json
{
  "entry_camera": {
    "url": "rtsp://username:password@camera-ip:554/stream",
    "enabled": true
  },
  "overhead_cameras": [
    {
      "id": "overhead_cam_1",
      "url": "rtsp://username:password@camera-ip:554/stream",
      "enabled": true
    }
  ]
}
```

### Slot Configuration

Edit `config/slots.json` to match your parking layout:
- Adjust coordinates based on camera perspective
- Calibrate homography matrix for each camera
- Define navigation paths

### Pricing Configuration

Edit `config/pricing.json`:
```json
{
  "first_hour_rate": 50,
  "additional_hour_rate": 30,
  "grace_period_minutes": 10
}
```

## Model Training (Production)

### Train License Plate Detector

```bash
cd cv-service

# Download license plate dataset (e.g., OpenALPR)
# Prepare data.yaml file

# Train YOLOv8
yolo train \
  data=./datasets/plates/data.yaml \
  model=yolov8n.pt \
  epochs=100 \
  imgsz=640 \
  batch=16

# Copy trained model
cp runs/detect/train/weights/best.pt weights/yolov8n-plates.pt
```

### Train Slot Classifier

```bash
# Download parking dataset (PKLot or CNRPark-EXT)
# Organize as: datasets/parking_slots/{empty,occupied}/

python train_slot_classifier.py \
  --data-dir ./datasets/parking_slots \
  --epochs 50 \
  --batch-size 32

# Model saved to weights/resnet50-slots.pth
```

## SSL/HTTPS Setup

### Using Let's Encrypt with Nginx

```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Get certificate
sudo certbot --nginx -d parking.yourdomain.com

# Auto-renewal
sudo certbot renew --dry-run
```

Update `docker-compose.yml` to mount SSL certificates:
```yaml
nginx:
  volumes:
    - /etc/letsencrypt:/etc/letsencrypt:ro
```

## Monitoring & Logging

### Prometheus + Grafana

```bash
# Add to docker-compose.yml
prometheus:
  image: prom/prometheus
  volumes:
    - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml

grafana:
  image: grafana/grafana
  ports:
    - "3001:3000"
```

### ELK Stack for Logs

```bash
# Deploy ELK
docker-compose -f docker-compose.elk.yml up
```

## Backup Strategy

### MongoDB Backup
```bash
# Automated daily backup
0 2 * * * mongodump --out /backups/$(date +\%Y\%m\%d)
```

### Application Data Backup
```bash
# Backup volumes
docker run --rm -v parking_mongodb_data:/data -v $(pwd):/backup alpine \
  tar czf /backup/mongodb-backup-$(date +%Y%m%d).tar.gz /data
```

## Troubleshooting

### Common Issues

#### CV Service Not Detecting Plates
```bash
# Check logs
docker logs parking_cv_service

# Test camera connection
ffplay rtsp://username:password@camera-ip:554/stream

# Verify model weights
ls -lh cv-service/weights/

# Check GPU availability (if using CUDA)
docker exec parking_cv_service python -c "import torch; print(torch.cuda.is_available())"
```

#### Backend Connection Issues
```bash
# Check MongoDB connection
docker exec parking_mongodb mongosh --eval "db.runCommand({ connectionStatus: 1 })"

# Check Redis
docker exec parking_redis redis-cli ping

# View backend logs
docker logs -f parking_backend
```

#### Frontend Not Loading
```bash
# Check nginx logs
docker logs parking_frontend

# Verify environment variables
docker exec parking_frontend env | grep VITE_

# Test API connection
curl http://localhost:5000/health
```

### Performance Optimization

#### CV Service Optimization
```bash
# Use GPU
MODEL_DEVICE=cuda

# Reduce FPS
PROCESSING_FPS=5

# Batch processing
BATCH_SIZE=8
```

#### Backend Optimization
```bash
# Enable Redis caching
# Increase MongoDB connection pool
# Use load balancer for multiple instances
```

#### Database Indexing
```javascript
// Run in MongoDB shell
db.vehicles.createIndex({ plateNumber: 1, status: 1 })
db.slots.createIndex({ status: 1, zone: 1 })
db.transactions.createIndex({ createdAt: -1 })
```

## Security Best Practices

1. **Change default credentials** in all .env files
2. **Enable firewall** rules
3. **Use HTTPS** in production
4. **Implement rate limiting** (already configured)
5. **Regular security updates**
   ```bash
   docker-compose pull
   docker-compose up -d
   ```

## Scaling Guide

### Horizontal Scaling
```bash
# Scale CV service for multiple cameras
docker-compose up -d --scale cv-service=3

# Scale backend
docker-compose up -d --scale backend=2
```

### Load Balancing
```nginx
# nginx.conf
upstream backend {
    server backend1:5000;
    server backend2:5000;
    server backend3:5000;
}
```

## Support

For issues and questions:
- GitHub Issues: [Repository Issues](../../issues)
- Email: support@smartparking.com
- Documentation: [Full Docs](./README.md)
