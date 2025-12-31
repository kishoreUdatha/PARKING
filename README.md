# Smart Parking Lot Management System

A production-ready Smart Parking Management System with Automatic License Plate Recognition (ALPR), Real-Time Slot Detection using Computer Vision, Live Dashboard, Slot Booking with Navigation, and Automated Billing.

## Features

- **Automatic License Plate Recognition (ALPR)**: YOLOv8 + PaddleOCR for entry/exit detection
- **Real-Time Slot Occupancy Detection**: ResNet50 binary classifier with perspective transform
- **Live Dashboard**: Real-time updates via Socket.io for admin and users
- **Slot Reservation & Navigation**: Book slots and get in-parking navigation guidance
- **Automated Billing**: Calculate fees, generate receipts, integrate Razorpay/UPI payments
- **Multi-camera Support**: Handle multiple RTSP/HTTP streams
- **Mobile Responsive**: Works seamlessly on desktop and mobile devices

## Tech Stack

### Backend
- Node.js + Express.js
- MongoDB (Mongoose ODM)
- Socket.io (Real-time communication)
- Redis (Pub/Sub between services)

### Computer Vision Service
- Python 3.9+
- FastAPI
- YOLOv8 (Ultralytics)
- PyTorch + torchvision
- OpenCV
- PaddleOCR / EasyOCR
- Socket.io-client

### Frontend
- React.js 18+ (Vite)
- Socket.io-client
- Tailwind CSS
- Recharts (Analytics)
- Axios

### DevOps
- Docker + Docker Compose
- ESLint + Prettier

## Project Structure

```
smart-parking-system/
├── backend/                    # Node.js Express backend
│   ├── src/
│   │   ├── config/            # Database, Redis, Socket.io config
│   │   ├── controllers/       # API controllers
│   │   ├── models/            # Mongoose models
│   │   ├── routes/            # Express routes
│   │   ├── middleware/        # Auth, validation, error handling
│   │   └── utils/             # Helper functions
│   ├── logs/                  # Application logs
│   └── server.js              # Entry point
├── cv-service/                # Python CV service
│   ├── models/                # YOLOv8, ResNet models
│   ├── utils/                 # Image processing utilities
│   ├── config/                # Camera configs, slot coordinates
│   ├── weights/               # Pre-trained model weights
│   └── main.py                # FastAPI app
├── frontend/                  # React frontend
│   ├── src/
│   │   ├── components/        # Reusable components
│   │   ├── pages/             # Dashboard pages
│   │   ├── services/          # API services
│   │   ├── hooks/             # Custom React hooks
│   │   └── context/           # Context providers
│   └── public/
├── config/                    # Shared configuration
├── docker/                    # Docker files
└── docker-compose.yml
```

## Prerequisites

- Node.js 18+ and npm/yarn
- Python 3.9+
- MongoDB 6+
- Redis 7+
- Docker & Docker Compose (for containerized deployment)
- CUDA-capable GPU (optional, for faster CV processing)

## Quick Start with Docker

```bash
# Clone the repository
git clone <repository-url>
cd smart-parking-system

# Create environment files
cp backend/.env.example backend/.env
cp cv-service/.env.example cv-service/.env
cp frontend/.env.example frontend/.env

# Edit .env files with your configuration

# Build and run with Docker Compose
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:5000
# CV Service: http://localhost:8000
```

## Manual Setup

### 1. Backend Setup

```bash
cd backend
npm install
cp .env.example .env
# Edit .env with your MongoDB, Redis URLs
npm run dev
```

### 2. CV Service Setup

```bash
cd cv-service
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Download pre-trained weights
python download_weights.py

cp .env.example .env
# Edit .env with camera URLs
python main.py
```

### 3. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
# Edit .env with backend API URL
npm run dev
```

## Configuration

### Camera Configuration (`config/cameras.json`)

```json
{
  "entry_camera": {
    "url": "rtsp://admin:password@192.168.1.10:554/stream",
    "type": "entry"
  },
  "exit_camera": {
    "url": "rtsp://admin:password@192.168.1.11:554/stream",
    "type": "exit"
  },
  "overhead_cameras": [
    {
      "id": "cam1",
      "url": "rtsp://admin:password@192.168.1.12:554/stream",
      "coverage_area": "A1-A20"
    }
  ]
}
```

### Parking Slot Configuration (`config/slots.json`)

```json
{
  "camera1": {
    "homography_matrix": [[1,0,0],[0,1,0],[0,0,1]],
    "slots": [
      {
        "id": "A1",
        "coordinates": [[100,100],[200,100],[200,200],[100,200]],
        "type": "regular"
      }
    ]
  }
}
```

### Pricing Configuration (`config/pricing.json`)

```json
{
  "first_hour": 50,
  "additional_hour": 30,
  "grace_period_minutes": 10,
  "currency": "INR"
}
```

## API Documentation

### Authentication
All protected endpoints require JWT token in header:
```
Authorization: Bearer <token>
```

### Key Endpoints

#### Parking Operations
- `POST /api/entry` - Register vehicle entry
- `POST /api/exit` - Process vehicle exit
- `GET /api/slots` - Get all slot statuses
- `POST /api/reservations` - Reserve a slot

#### Admin
- `GET /api/admin/dashboard` - Dashboard stats
- `GET /api/admin/transactions` - Transaction history
- `GET /api/admin/vehicles` - Currently parked vehicles

#### Payments
- `POST /api/payments/create` - Create payment order
- `POST /api/payments/verify` - Verify payment

Full API documentation: [Postman Collection](./postman_collection.json)

## WebSocket Events

### Client → Server
- `join-admin` - Join admin dashboard room
- `join-user` - Join user dashboard room
- `request-slot-update` - Request current slot status

### Server → Client
- `slot-update` - Real-time slot status update
- `vehicle-entry` - New vehicle entered
- `vehicle-exit` - Vehicle exited
- `reservation-update` - Reservation status changed

## Model Training

### Slot Occupancy Classifier

```bash
cd cv-service
python train_slot_classifier.py \
  --dataset ./datasets/parking_slots \
  --epochs 50 \
  --batch-size 32 \
  --model resnet50
```

### License Plate Detection

We use pre-trained YOLOv8 on license plates. To fine-tune:

```bash
yolo train \
  data=./datasets/plates/data.yaml \
  model=yolov8n.pt \
  epochs=100 \
  imgsz=640
```

## Testing

### Backend Tests
```bash
cd backend
npm test
npm run test:coverage
```

### CV Service Tests
```bash
cd cv-service
pytest tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## Performance Optimization

- **CV Processing**: Use GPU acceleration (CUDA) for 5-10x speedup
- **Redis Caching**: Cache slot status to reduce DB queries
- **Load Balancing**: Use multiple CV service instances behind Nginx
- **CDN**: Serve static frontend assets via CDN

## Deployment

### Production Environment Variables

Create `.env.production` files with:
- Secure MongoDB connection strings (MongoDB Atlas)
- Redis URL (Redis Cloud or ElastiCache)
- Payment gateway credentials (Razorpay/Stripe)
- RTSP camera URLs
- JWT secret keys

### Deploy with Docker Swarm

```bash
docker stack deploy -c docker-compose.prod.yml parking-system
```

## Monitoring & Logs

- Application logs: `backend/logs/` and `cv-service/logs/`
- Health checks: `GET /health` on all services
- Metrics: Prometheus + Grafana (optional)

## Troubleshooting

### CV Service not detecting plates
- Check camera stream is accessible
- Verify YOLO weights are downloaded
- Adjust detection confidence threshold in config

### Slot detection inaccurate
- Calibrate homography matrix for camera perspective
- Retrain classifier with more diverse dataset
- Adjust lighting preprocessing parameters

### WebSocket disconnections
- Check CORS settings
- Verify Socket.io client version compatibility
- Increase timeout in production

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

MIT License - see LICENSE file

## Support

For issues and questions:
- GitHub Issues: [Create an issue](../../issues)
- Email: support@smartparking.com

## Credits

Built with:
- [YOLOv8](https://github.com/ultralytics/ultralytics)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [Socket.io](https://socket.io/)
- [React](https://reactjs.org/)
