from app import create_app, socketio, camera_service
from app.services.camera_service import CameraService
from app.extensions import db
import os

# Create Flask app
app = create_app(os.getenv('FLASK_ENV', 'development'))

# Initialize camera service
if camera_service is None:
    from app import camera_service as cs
    cs = CameraService(socketio, db)

    # Start camera service automatically on app startup
    with app.app_context():
        try:
            cs.start()
            print("Camera service started automatically")
        except Exception as e:
            print(f"Failed to start camera service: {e}")


@app.route('/')
def index():
    """Root endpoint"""
    return {
        'message': 'Smart Parking Management System API',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': {
            'vehicles': '/api/vehicles',
            'slots': '/api/slots',
            'reservations': '/api/reservations',
            'billing': '/api/billing',
            'admin': '/api/admin'
        }
    }


@app.route('/health')
def health():
    """Health check endpoint"""
    return {'status': 'healthy', 'service': 'Smart Parking System'}


if __name__ == '__main__':
    # Run with SocketIO support
    socketio.run(
        app,
        host=app.config['HOST'],
        port=app.config['PORT'],
        debug=app.config['DEBUG'],
        use_reloader=False  # Disable reloader to avoid starting camera service twice
    )
