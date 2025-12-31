# Quick Setup Guide

## Windows Setup

### 1. Install Prerequisites
- Python 3.10+ from https://www.python.org/downloads/
- Node.js 18+ from https://nodejs.org/

### 2. Setup Steps
```cmd
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Copy environment file
copy .env.example .env

# Initialize database
python -c "from app import create_app, db; app=create_app(); app.app_context().push(); db.create_all()"

# Initialize parking slots
python -c "from app import create_app; from app.models import ParkingSlot; from app.extensions import db; import json; app=create_app(); app.app_context().push(); config=json.load(open('config/parking_slots.json')); [db.session.add(ParkingSlot(slot_number=f\"{s['zone']}{s['id']}\", zone=s['zone'], slot_type=s['type'], coordinates=json.dumps(s['coordinates']))) for s in config['slots']]; db.session.commit(); print('Slots initialized')"

# Install frontend dependencies
cd frontend
npm install
cd ..
```

### 3. Run the Application
```cmd
# Option 1: Use the batch script
run_dev.bat

# Option 2: Run manually
# Terminal 1 - Backend
python app.py

# Terminal 2 - Frontend
cd frontend
npm run dev
```

Access:
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000

## Linux/Mac Setup

### 1. Install Prerequisites
```bash
# Python 3.10+
sudo apt install python3.10 python3-pip

# Node.js 18+
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install nodejs
```

### 2. Setup Steps
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Initialize database
flask init-db
flask init-slots

# Install frontend dependencies
cd frontend
npm install
cd ..
```

### 3. Run the Application
```bash
# Make script executable
chmod +x run_dev.sh

# Run
./run_dev.sh
```

## Docker Setup (Simplest)

### 1. Install Docker
- Windows: https://docs.docker.com/desktop/windows/install/
- Linux: `curl -fsSL https://get.docker.com | sh`

### 2. Run
```bash
# Build and start
docker-compose up -d

# Initialize database
docker-compose exec parking-app flask init-db
docker-compose exec parking-app flask init-slots

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

Access: http://localhost:5000

## Configuration

### Camera URLs
Edit `.env`:
```bash
# For webcam (testing)
ENTRY_CAMERA_URL=0
EXIT_CAMERA_URL=0
PARKING_LOT_CAMERA_URL=0

# For IP cameras
ENTRY_CAMERA_URL=rtsp://admin:password@192.168.1.10:554/stream
```

### Billing Rates
Edit `.env`:
```bash
BASE_RATE=20
HOURLY_RATE=30
DAILY_RATE=200
GRACE_PERIOD_MINUTES=15
```

## Verification

### Test Backend
```bash
curl http://localhost:5000/health
```

### Test API
```bash
# Get all slots
curl http://localhost:5000/api/slots

# Get dashboard stats
curl http://localhost:5000/api/admin/dashboard
```

### Test Frontend
Open browser: http://localhost:3000

## Troubleshooting

### Port Already in Use
```bash
# Windows - Kill process on port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux
lsof -ti:5000 | xargs kill -9
```

### Module Not Found
```bash
# Ensure virtual environment is activated
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Database Errors
```bash
# Reset database
rm parking.db
flask init-db
flask init-slots
```

### Frontend Build Errors
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

## Next Steps

1. Configure your camera URLs in `.env`
2. Adjust parking slot coordinates in `config/parking_slots.json`
3. Customize billing rates in `.env`
4. Train custom YOLO model for your region's license plates
5. Set up production deployment with HTTPS

## Quick Test

### Manual Vehicle Entry Test
```bash
curl -X POST http://localhost:5000/api/entry \
  -H "Content-Type: application/json" \
  -d '{"license_plate":"TEST123"}'
```

### Manual Vehicle Exit Test
```bash
curl -X POST http://localhost:5000/api/exit \
  -H "Content-Type: application/json" \
  -d '{"license_plate":"TEST123","payment_method":"cash"}'
```

### Create Reservation Test
```bash
curl -X POST http://localhost:5000/api/reservations \
  -H "Content-Type: application/json" \
  -d '{"license_plate":"TEST456","user_phone":"+919876543210"}'
```

## Production Deployment

See README.md for full production deployment guide with:
- SSL/HTTPS setup
- Reverse proxy configuration
- Database backup strategies
- Monitoring and logging
- Security best practices
