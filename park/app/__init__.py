from flask import Flask
from flask_cors import CORS
from config.config import config
from app.extensions import db, socketio
import os


camera_service = None  # Global camera service instance


def create_app(config_name='development'):
    """Application factory pattern"""
    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # Initialize extensions
    db.init_app(app)
    socketio.init_app(app)
    CORS(app)

    # Register blueprints
    from app.routes import api_bp
    app.register_blueprint(api_bp)

    # Register SocketIO events
    import app.socketio_events

    # Create database tables
    with app.app_context():
        db.create_all()
        print("Database tables created")

    # Register CLI commands
    register_commands(app)

    return app


def register_commands(app):
    """Register CLI commands"""

    @app.cli.command('init-db')
    def init_db():
        """Initialize database with tables"""
        db.create_all()
        print('Database initialized')

    @app.cli.command('init-slots')
    def init_slots():
        """Initialize parking slots from configuration"""
        import json
        from app.models import ParkingSlot

        with open(app.config['PARKING_SLOTS_CONFIG'], 'r') as f:
            config_data = json.load(f)

        slots_data = config_data.get('slots', [])
        created_count = 0

        for slot_data in slots_data:
            slot_id = slot_data.get('id')
            slot_number = f"{slot_data.get('zone')}{slot_id}"

            existing = ParkingSlot.query.filter_by(slot_number=slot_number).first()
            if not existing:
                slot = ParkingSlot(
                    slot_number=slot_number,
                    zone=slot_data.get('zone'),
                    slot_type=slot_data.get('type'),
                    coordinates=json.dumps(slot_data.get('coordinates'))
                )
                db.session.add(slot)
                created_count += 1

        db.session.commit()
        print(f'Created {created_count} parking slots')

    @app.cli.command('start-cameras')
    def start_cameras():
        """Start camera service"""
        global camera_service
        from app.services.camera_service import CameraService

        if camera_service is None:
            camera_service = CameraService(socketio, db)

        camera_service.start()
        print('Camera service started')
