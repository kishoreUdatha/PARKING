from flask import Blueprint

# Create blueprints
api_bp = Blueprint('api', __name__, url_prefix='/api')

from app.routes import parking, slots, reservations, billing, admin

__all__ = ['api_bp']
