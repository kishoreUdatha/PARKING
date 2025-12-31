# Smart Parking Management System

A complete, production-ready smart parking management system built with Flask, SQLite, YOLOv8, and React.js. Features real-time parking slot monitoring, automatic license plate recognition, slot reservations, and automated billing.

## Features

### Core Functionality
- **YOLOv8 License Plate Detection**: Automatic vehicle detection and license plate recognition using YOLOv8 + EasyOCR
- **Real-time Slot Occupancy Detection**: Bird's-eye view monitoring using ResNet18 for slot status detection
- **Live Dashboard**: Real-time updates via WebSocket (Flask-SocketIO) showing green/red slot status
- **Slot Reservation System**: Reserve parking slots with 10-minute hold time
- **Automatic Billing**: Calculate charges based on parking duration with grace period support
- **PDF Receipt Generation**: Automatic receipt generation with detailed billing breakdown

### Technical Features
- **Single Flask + SQLite Architecture**: No Node.js, MongoDB, or separate services required
- **Background Processing**: Multi-threaded camera processing that doesn't block Flask
- **WebSocket Real-time Updates**: Instant dashboard updates when vehicles enter/exit
- **RESTful API**: Complete API for all parking operations
- **Docker Support**: Single Docker Compose file for easy deployment

## Technology Stack

### Backend
- **Flask** - Web framework
- **Flask-SocketIO** - WebSocket support for real-time updates
- **SQLAlchemy** - ORM for database operations
- **SQLite** - Lightweight database
- **Eventlet** - Async support for SocketIO

### Computer Vision
- **Ultralytics YOLOv8** - Vehicle and license plate detection
- **EasyOCR** - Optical character recognition
- **PyTorch** - Deep learning framework
- **OpenCV** - Image processing
- **ResNet18** - Parking slot occupancy detection

### Frontend
- **React.js** - UI framework
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **Socket.IO Client** - WebSocket client
- **Axios** - HTTP client
- **Recharts** - Data visualization

## Project Structure

```
park/
├── app/
│   ├── models/              # SQLAlchemy database models
│   │   ├── vehicle.py
│   │   ├── parking_slot.py
│   │   ├── reservation.py
│   │   └── transaction.py
│   ├── routes/              # API endpoints
│   │   ├── parking.py       # Vehicle entry/exit
│   │   ├── slots.py         # Slot management
│   │   ├── reservations.py  # Reservation system
│   │   ├── billing.py       # Billing & transactions
│   │   └── admin.py         # Admin operations
│   ├── services/            # Business logic
│   │   ├── camera_service.py           # Background camera processing
│   │   ├── license_plate_detector.py   # YOLOv8 + OCR
│   │   ├── slot_detector.py            # ResNet slot detection
│   │   └── billing_service.py          # Billing & receipt generation
│   ├── extensions.py        # Flask extensions
│   └── socketio_events.py   # SocketIO event handlers
├── config/
│   ├── config.py            # Application configuration
│   └── parking_slots.json   # Slot coordinates configuration
├── frontend/                # React.js frontend
│   ├── src/
│   │   ├── pages/           # Page components
│   │   ├── components/      # Reusable components
│   │   └── services/        # API & Socket services
│   ├── package.json
│   └── vite.config.js
├── models/                  # ML model files (.pt files)
├── uploads/                 # Entry/exit images and receipts
├── logs/                    # Application logs
├── app.py                   # Main application entry point
├── requirements.txt         # Python dependencies
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 18+ (for frontend development)
- Docker & Docker Compose (optional)

### Method 1: Local Development Setup

#### 1. Clone the Repository
```bash
cd C:\Users\KishoreUdatha\Desktop\SHIVA\PARKING\park
```

#### 2. Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

#### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

#### 4. Configure Environment
```bash
# Copy example env file
copy .env.example .env

# Edit .env and configure your settings
# Especially camera URLs if using real cameras
```

#### 5. Initialize Database
```bash
# Initialize database and create tables
flask init-db

# Load parking slots configuration
flask init-slots
```

#### 6. Install Frontend Dependencies
```bash
cd frontend
npm install
```

#### 7. Run the Application

**Terminal 1: Backend (Flask)**
```bash
python app.py
```

**Terminal 2: Frontend (React)**
```bash
cd frontend
npm run dev
```

The application will be available at:
- Backend API: http://localhost:5000
- Frontend: http://localhost:3000

### Method 2: Docker Deployment

#### 1. Configure Environment
```bash
# Edit docker-compose.yml and set your camera URLs
# Edit other configuration as needed
```

#### 2. Build and Run
```bash
docker-compose up -d
```

#### 3. Initialize Database
```bash
docker-compose exec parking-app flask init-db
docker-compose exec parking-app flask init-slots
```

The application will be available at http://localhost:5000

## Configuration

### Camera URLs
Edit `.env` or `docker-compose.yml`:
```bash
# For webcam (default)
ENTRY_CAMERA_URL=0
EXIT_CAMERA_URL=0
PARKING_LOT_CAMERA_URL=0

# For RTSP cameras
ENTRY_CAMERA_URL=rtsp://admin:password@192.168.1.10/stream
EXIT_CAMERA_URL=rtsp://admin:password@192.168.1.11/stream
PARKING_LOT_CAMERA_URL=rtsp://admin:password@192.168.1.12/stream
```

### Parking Slot Layout
Edit `config/parking_slots.json` to configure your parking lot layout:
```json
{
  "slots": [
    {
      "id": 1,
      "zone": "A",
      "coordinates": [100, 150, 200, 250],
      "type": "regular"
    }
  ]
}
```

Coordinates format: `[x1, y1, x2, y2]` representing bounding box on camera view.

### Billing Rates (Indian Rupees)
Edit `.env`:
```bash
BASE_RATE=20              # Base entry fee
HOURLY_RATE=30            # Per hour rate
DAILY_RATE=200            # Per day rate
MAX_DAILY_CHARGE=500      # Maximum daily charge
GRACE_PERIOD_MINUTES=15   # Free grace period
```

## API Endpoints

### Vehicles
- `POST /api/entry` - Register vehicle entry
- `POST /api/exit` - Process vehicle exit
- `GET /api/vehicles` - Get all vehicles
- `GET /api/vehicles/:id` - Get vehicle by ID
- `GET /api/vehicles/plate/:plate` - Get vehicle by license plate

### Parking Slots
- `GET /api/slots` - Get all slots with status
- `GET /api/slots/:id` - Get specific slot
- `GET /api/slots/available` - Get available slots
- `GET /api/slots/summary` - Get occupancy summary
- `PUT /api/slots/:id/update` - Update slot status (admin)

### Reservations
- `POST /api/reservations` - Create reservation
- `GET /api/reservations` - Get all reservations
- `GET /api/reservations/:id` - Get specific reservation
- `POST /api/reservations/:id/cancel` - Cancel reservation
- `POST /api/reservations/:id/fulfill` - Fulfill reservation

### Billing
- `GET /api/billing/pricing` - Get pricing information
- `POST /api/billing/calculate` - Calculate charges
- `GET /api/billing/transactions` - Get all transactions
- `GET /api/billing/transactions/:id` - Get specific transaction
- `GET /api/billing/transactions/:id/receipt` - Download receipt PDF
- `GET /api/billing/revenue` - Get revenue summary

### Admin
- `GET /api/admin/dashboard` - Get dashboard statistics
- `GET /api/admin/camera-status` - Get camera service status
- `GET /api/admin/health` - Health check
- `POST /api/admin/init-slots` - Initialize slots from config

## WebSocket Events

### Client → Server
- `connect` - Connect to server
- `join_dashboard` - Join dashboard room
- `request_slot_status` - Request current slot status
- `request_vehicle_status` - Request vehicle status
- `request_reservations` - Request active reservations

### Server → Client
- `connection_response` - Connection confirmation
- `slot_status_update` - Real-time slot status updates
- `vehicle_entry` - Vehicle entry detected
- `vehicle_exit` - Vehicle exit detected
- `reservation_created` - New reservation created
- `reservation_expired` - Reservation expired

## Usage Examples

### Create a Reservation
```bash
curl -X POST http://localhost:5000/api/reservations \
  -H "Content-Type: application/json" \
  -d '{
    "license_plate": "MH12AB1234",
    "user_phone": "+919876543210",
    "user_email": "user@example.com",
    "slot_type": "regular"
  }'
```

### Process Vehicle Entry
```bash
curl -X POST http://localhost:5000/api/entry \
  -H "Content-Type: application/json" \
  -d '{
    "license_plate": "MH12AB1234",
    "image_path": "/uploads/entry_image.jpg"
  }'
```

### Process Vehicle Exit
```bash
curl -X POST http://localhost:5000/api/exit \
  -H "Content-Type: application/json" \
  -d '{
    "license_plate": "MH12AB1234",
    "payment_method": "upi"
  }'
```

## Computer Vision Setup

### YOLOv8 Model
The system automatically downloads YOLOv8n model on first run. For better accuracy:
1. Train a custom model on license plate dataset
2. Place trained model in `models/` directory
3. Update `YOLO_MODEL_PATH` in `.env`

### Slot Detection
The slot detector uses ResNet18. For production:
1. Collect dataset of occupied/empty parking slots
2. Train the model (training script not included)
3. Replace the model weights in the detector

### Camera Calibration
For accurate slot detection:
1. Install cameras at optimal bird's-eye view angle
2. Update slot coordinates in `parking_slots.json`
3. Test detection and adjust thresholds

## Deployment

### Production Checklist
- [ ] Change `SECRET_KEY` in `.env`
- [ ] Set `DEBUG=False`
- [ ] Configure real camera URLs
- [ ] Set up HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Set up monitoring and logging
- [ ] Configure backup for database
- [ ] Train custom YOLO model for your region's license plates

### Performance Optimization
- Use GPU for computer vision (update Dockerfile for CUDA support)
- Adjust `SLOT_DETECTION_INTERVAL` based on camera FPS
- Use Redis for SocketIO message queue in multi-worker setup
- Implement caching for frequently accessed data

## Troubleshooting

### Camera Not Connecting
- Check camera URL format
- Verify network connectivity
- Test with VLC media player first
- Check firewall rules

### License Plate Not Detected
- Improve lighting conditions
- Adjust YOLO confidence threshold
- Train custom model for your region
- Check camera angle and resolution

### Slot Detection Inaccurate
- Verify slot coordinates in config
- Adjust detection thresholds
- Collect training data and retrain model
- Check camera view angle

### WebSocket Connection Failed
- Check CORS settings
- Verify SocketIO configuration
- Check firewall/proxy settings
- Use polling fallback if needed

## Development

### Running Tests
```bash
pytest tests/
```

### Code Style
```bash
black app/
flake8 app/
```

### Database Migrations
```bash
flask db init
flask db migrate -m "Description"
flask db upgrade
```

## Contributing
This is a complete system ready for customization. Feel free to:
- Add authentication and user management
- Implement mobile app integration
- Add payment gateway integration
- Enhance CV models with more training data
- Add navigation system for finding slots

## License
MIT License - Free for commercial and personal use

## Support
For issues and questions:
- Check troubleshooting section
- Review API documentation
- Check logs in `logs/` directory

## Acknowledgments
- Ultralytics for YOLOv8
- EasyOCR for OCR capabilities
- Flask ecosystem for backend framework
- React community for frontend tools

---

Built with ❤️ for smart city parking solutions
