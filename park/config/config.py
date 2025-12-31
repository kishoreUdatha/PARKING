import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""

    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True') == 'True'

    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///parking.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    # Server
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))

    # Camera URLs
    ENTRY_CAMERA_URL = os.getenv('ENTRY_CAMERA_URL', '0')  # 0 for webcam, or RTSP URL
    EXIT_CAMERA_URL = os.getenv('EXIT_CAMERA_URL', '0')
    PARKING_LOT_CAMERA_URL = os.getenv('PARKING_LOT_CAMERA_URL', '0')

    # Parking Configuration
    TOTAL_SLOTS = int(os.getenv('TOTAL_SLOTS', 50))
    RESERVATION_HOLD_MINUTES = int(os.getenv('RESERVATION_HOLD_MINUTES', 10))
    GRACE_PERIOD_MINUTES = int(os.getenv('GRACE_PERIOD_MINUTES', 15))

    # Billing Configuration (Indian Rupees)
    BASE_RATE = float(os.getenv('BASE_RATE', 20))  # Base entry fee
    HOURLY_RATE = float(os.getenv('HOURLY_RATE', 30))  # Per hour
    DAILY_RATE = float(os.getenv('DAILY_RATE', 200))  # Per day
    MAX_DAILY_CHARGE = float(os.getenv('MAX_DAILY_CHARGE', 500))  # Maximum per day

    # Computer Vision
    YOLO_MODEL_PATH = os.getenv('YOLO_MODEL_PATH', 'models/yolov8n.pt')
    YOLO_CONFIDENCE = float(os.getenv('YOLO_CONFIDENCE', 0.5))
    OCR_LANGUAGES = os.getenv('OCR_LANGUAGES', 'en').split(',')
    SLOT_DETECTION_INTERVAL = int(os.getenv('SLOT_DETECTION_INTERVAL', 5))

    # SocketIO
    SOCKETIO_ASYNC_MODE = os.getenv('SOCKETIO_ASYNC_MODE', 'eventlet')
    SOCKETIO_CORS_ALLOWED_ORIGINS = "*"

    # File Paths
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    MODELS_DIR = os.path.join(BASE_DIR, 'models')
    UPLOADS_DIR = os.path.join(BASE_DIR, 'uploads')
    LOGS_DIR = os.path.join(BASE_DIR, 'logs')
    CONFIG_DIR = os.path.join(BASE_DIR, 'config')
    FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend', 'dist')

    # Parking Slots Configuration
    PARKING_SLOTS_CONFIG = os.path.join(CONFIG_DIR, 'parking_slots.json')

    @staticmethod
    def init_app(app):
        """Initialize application"""
        # Create directories if they don't exist
        os.makedirs(Config.MODELS_DIR, exist_ok=True)
        os.makedirs(Config.UPLOADS_DIR, exist_ok=True)
        os.makedirs(Config.LOGS_DIR, exist_ok=True)


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///test_parking.db'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
