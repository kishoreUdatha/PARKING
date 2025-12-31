# Getting Started - Smart Parking Management System

## 🚀 Quick Start Guide (5 Minutes)

This guide will help you get the Smart Parking System running locally in under 5 minutes.

### Prerequisites Check

Before starting, ensure you have:
- ✅ Docker Desktop installed and running
- ✅ Docker Compose v2.0+
- ✅ 8GB RAM available
- ✅ 10GB free disk space
- ✅ Internet connection (for downloading images)

**Verify Installation:**
```bash
docker --version        # Should show v20.10+
docker-compose --version # Should show v2.0+
```

### Step-by-Step Setup

#### 1. Navigate to Project Directory
```bash
cd C:\Users\KishoreUdatha\Desktop\SHIVA\PARKING
```

#### 2. Create Environment Files
```bash
# Backend environment
cp backend\.env.example backend\.env

# CV Service environment
cp cv-service\.env.example cv-service\.env

# Frontend environment
cp frontend\.env.example frontend\.env
```

#### 3. (Optional) Configure Razorpay for Payments
Edit `backend\.env` and add your Razorpay credentials:
```env
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxx
RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxxxx
```

> **Note:** System works without Razorpay - payments can be recorded manually.

#### 4. Download Model Weights
```bash
cd cv-service
python download_weights.py
cd ..
```

This downloads YOLOv8 base model. For production, you'll want to train on license plate data.

#### 5. Start All Services
```bash
docker-compose up --build
```

**First-time startup takes 3-5 minutes** to:
- Pull Docker images
- Install dependencies
- Build services
- Initialize database

**Watch for these success messages:**
```
✓ MongoDB Connected
✓ Redis client connected
✓ Socket.io enabled for real-time updates
✓ Server running on port 5000
✓ CV Service initialized successfully
✓ Frontend ready
```

#### 6. Access the Application

Once all services are running:

| Service | URL | Description |
|---------|-----|-------------|
| **Landing Page** | http://localhost:3000 | Main entry point |
| **User Dashboard** | http://localhost:3000/user | Find & reserve parking |
| **Admin Dashboard** | http://localhost:3000/admin | Monitor parking lot |
| **Backend API** | http://localhost:5000 | REST API endpoints |
| **CV Service** | http://localhost:8000 | Computer vision API |

### 🎮 First-Time Usage Guide

#### For Users (Finding Parking)

1. **Open User Dashboard**: http://localhost:3000/user
2. **View Available Slots**: Green slots are available
3. **Reserve a Slot**: Click on a green slot
4. **Fill Reservation Form**:
   - Name: Your name
   - Phone: 10-digit number
   - Plate (optional): Your vehicle number
5. **Confirm**: Click "Confirm Reservation"
6. **Navigation**: You'll see directions to your slot

#### For Admins (Monitoring)

1. **Open Admin Dashboard**: http://localhost:3000/admin
2. **View Statistics**:
   - Total slots
   - Available slots
   - Occupied slots
   - Occupancy rate
3. **Monitor Parking Grid**: Color-coded slots update in real-time
4. **Track Vehicles**: See currently parked vehicles table
5. **Watch Real-Time Updates**: New entries/exits appear automatically

### 🧪 Testing the System

#### Test Vehicle Entry (API)

Using PowerShell or Command Prompt:
```powershell
# Test entry
curl -X POST http://localhost:5000/api/parking/entry `
  -H "Content-Type: application/json" `
  -d '{"plateNumber":"DL01AB1234","assignedSlot":"A1","zone":"A","floor":1}'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Vehicle entry registered successfully",
  "data": {
    "vehicle": { ... },
    "navigation": "Navigate to Zone A → Find slot A1"
  }
}
```

**Check Admin Dashboard**: Slot A1 should turn RED (occupied)

#### Test Vehicle Exit

```powershell
curl -X POST http://localhost:5000/api/parking/exit `
  -H "Content-Type: application/json" `
  -d '{"plateNumber":"DL01AB1234","paymentMethod":"cash"}'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Exit processed successfully",
  "data": {
    "vehicle": { ... },
    "billing": {
      "duration": 45,
      "totalAmount": 50,
      "breakdown": { ... }
    }
  }
}
```

**Check Admin Dashboard**: Slot A1 should turn GREEN (available)

### 📱 Using with Real Cameras

#### Step 1: Update Camera Configuration

Edit `config/cameras.json`:
```json
{
  "entry_camera": {
    "url": "rtsp://admin:password@192.168.1.100:554/stream1",
    "enabled": true
  },
  "exit_camera": {
    "url": "rtsp://admin:password@192.168.1.101:554/stream1",
    "enabled": true
  },
  "overhead_cameras": [
    {
      "id": "overhead_cam_1",
      "url": "rtsp://admin:password@192.168.1.102:554/stream1",
      "coverage_area": "A1-A10",
      "enabled": true
    }
  ],
  "demo_mode": {
    "enabled": false  // Set to false for real cameras
  }
}
```

#### Step 2: Calibrate Slot Coordinates

Edit `config/slots.json` for each camera:
```json
{
  "overhead_cam_1": {
    "slots": [
      {
        "id": "A1",
        "coordinates": [[100,200], [300,200], [300,400], [100,400]]
      }
    ]
  }
}
```

**How to get coordinates:**
1. Capture a frame from your overhead camera
2. Open in image editor (Paint, GIMP, etc.)
3. Note down x,y coordinates of each slot's corners
4. Enter as 4-point polygon

#### Step 3: Test Camera Streams

```bash
# Test if camera is accessible
ffplay rtsp://admin:password@192.168.1.100:554/stream1
```

Press `q` to quit. If video plays, camera is working.

#### Step 4: Restart CV Service

```bash
docker-compose restart cv-service
```

Check logs:
```bash
docker logs -f parking_cv_service
```

You should see:
```
Started camera entry
Started camera exit
Started camera overhead_cam_1
```

### 🎓 Training Models for Production

#### License Plate Detection (YOLO)

**Option 1: Use Pre-trained Model** (Recommended for testing)
```bash
# Already done by download_weights.py
# Uses YOLOv8n which can detect objects but may not be optimized for plates
```

**Option 2: Fine-tune on License Plate Dataset** (Production)

1. **Download Dataset**:
   - [OpenALPR Dataset](https://github.com/openalpr/benchmarks)
   - [License Plate Dataset](https://www.kaggle.com/datasets/andrewmvd/car-plate-detection)

2. **Prepare Data**:
   ```
   datasets/plates/
   ├── images/
   │   ├── train/
   │   └── val/
   └── labels/
       ├── train/
       └── val/
   ```

3. **Create data.yaml**:
   ```yaml
   path: ./datasets/plates
   train: images/train
   val: images/val
   nc: 1
   names: ['license_plate']
   ```

4. **Train**:
   ```bash
   cd cv-service
   yolo train data=./datasets/plates/data.yaml model=yolov8n.pt epochs=100 imgsz=640
   cp runs/detect/train/weights/best.pt weights/yolov8n-plates.pt
   ```

#### Slot Occupancy Classification (ResNet)

1. **Download Dataset**:
   - [PKLot Dataset](http://www.inf.ufpr.br/vri/databases/PKLot.tar.gz)
   - [CNRPark-EXT](http://cnrpark.it/)

2. **Organize Data**:
   ```
   datasets/parking_slots/
   ├── empty/     # Empty slot images
   └── occupied/  # Occupied slot images
   ```

3. **Train** (placeholder script):
   ```python
   # cv-service/train_slot_classifier.py
   python train_slot_classifier.py \
     --data-dir ./datasets/parking_slots \
     --epochs 50 \
     --batch-size 32
   ```

   Model saved to `weights/resnet50-slots.pth`

4. **Restart CV Service**:
   ```bash
   docker-compose restart cv-service
   ```

### 🐛 Troubleshooting

#### Issue: Services won't start

**Check Docker is running:**
```bash
docker ps
```

**Check logs:**
```bash
docker-compose logs backend
docker-compose logs cv-service
docker-compose logs frontend
```

#### Issue: Frontend shows "Cannot connect to server"

**Verify backend is running:**
```bash
curl http://localhost:5000/health
```

**Check frontend .env:**
```env
VITE_API_URL=http://localhost:5000
VITE_SOCKET_URL=http://localhost:5000
```

**Rebuild frontend:**
```bash
docker-compose up --build frontend
```

#### Issue: CV Service not detecting plates

**Check camera connection:**
```bash
docker logs parking_cv_service
```

**Verify demo mode setting:**
```json
// config/cameras.json
"demo_mode": {
  "enabled": true  // Set to true if testing without cameras
}
```

**Check model weights exist:**
```bash
ls -lh cv-service/weights/
```

Should show:
- `yolov8n.pt` (base model)
- `yolov8n-plates.pt` (plate detector)
- `resnet50-slots.pth` (slot classifier, optional)

#### Issue: MongoDB connection failed

**Check MongoDB container:**
```bash
docker ps | grep mongodb
```

**Restart MongoDB:**
```bash
docker-compose restart mongodb
```

**Check connection string:**
```env
# backend/.env
MONGODB_URI=mongodb://admin:parking_admin_2024@mongodb:27017/smart_parking?authSource=admin
```

### 📊 Monitoring System Health

#### Check All Services
```bash
# View all running containers
docker-compose ps

# View resource usage
docker stats

# Check logs for all services
docker-compose logs -f
```

#### Health Check Endpoints
```bash
curl http://localhost:5000/health  # Backend
curl http://localhost:8000/health  # CV Service
curl http://localhost:3000/health  # Frontend
```

### 🛑 Stopping the System

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (deletes database data)
docker-compose down -v

# Stop and remove everything including images
docker-compose down --rmi all -v
```

### 🔄 Updating the System

```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up --build -d

# View logs to verify
docker-compose logs -f
```

### 📚 Next Steps

1. **Read Full Documentation**: [README.md](README.md)
2. **Deploy to Production**: [DEPLOYMENT.md](DEPLOYMENT.md)
3. **Understand Architecture**: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)
4. **Test APIs**: Import [postman_collection.json](postman_collection.json)
5. **Train Models**: Collect datasets and fine-tune

### 💡 Tips for Best Experience

1. **Use Chrome/Firefox**: Best compatibility for WebSocket updates
2. **Open Admin & User Dashboards Side-by-Side**: See real-time sync
3. **Enable Browser Console**: Watch Socket.io events
4. **Use Postman**: Easier API testing than curl
5. **Monitor Docker Logs**: Helpful for debugging

### 🎉 You're All Set!

Your Smart Parking Management System is now running. Explore the dashboards, test the APIs, and customize to your needs.

**Need Help?**
- Check logs: `docker-compose logs -f`
- GitHub Issues: [Report a bug](../../issues)
- Email: support@smartparking.com

---

**Happy Parking! 🚗🅿️**
