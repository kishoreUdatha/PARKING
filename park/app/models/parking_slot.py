from datetime import datetime
from app.extensions import db


class ParkingSlot(db.Model):
    """Parking slot model for managing parking spaces"""

    __tablename__ = 'parking_slots'

    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.String(10), unique=True, nullable=False, index=True)
    zone = db.Column(db.String(10), nullable=False)  # A, B, C, D, E
    slot_type = db.Column(db.String(20), default='regular')  # regular, handicap, electric
    is_occupied = db.Column(db.Boolean, default=False)
    is_reserved = db.Column(db.Boolean, default=False)
    coordinates = db.Column(db.String(100), nullable=True)  # JSON string: [x1, y1, x2, y2]
    current_vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=True)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    current_vehicle = db.relationship('Vehicle', back_populates='slot', foreign_keys=[current_vehicle_id])
    reservations = db.relationship('Reservation', back_populates='slot', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<ParkingSlot {self.slot_number} - {"Occupied" if self.is_occupied else "Available"}>'

    def to_dict(self):
        """Convert parking slot to dictionary"""
        return {
            'id': self.id,
            'slot_number': self.slot_number,
            'zone': self.zone,
            'slot_type': self.slot_type,
            'is_occupied': self.is_occupied,
            'is_reserved': self.is_reserved,
            'coordinates': self.coordinates,
            'current_vehicle_id': self.current_vehicle_id,
            'current_vehicle': self.current_vehicle.to_dict() if self.current_vehicle else None,
            'last_updated': self.last_updated.isoformat(),
            'created_at': self.created_at.isoformat(),
            'status': self.get_status()
        }

    def get_status(self):
        """Get current slot status"""
        if self.is_occupied:
            return 'occupied'
        elif self.is_reserved:
            return 'reserved'
        else:
            return 'available'

    @property
    def is_available(self):
        """Check if slot is available"""
        return not self.is_occupied and not self.is_reserved

    def mark_occupied(self, vehicle_id):
        """Mark slot as occupied"""
        self.is_occupied = True
        self.is_reserved = False
        self.current_vehicle_id = vehicle_id
        self.last_updated = datetime.utcnow()

    def mark_available(self):
        """Mark slot as available"""
        self.is_occupied = False
        self.is_reserved = False
        self.current_vehicle_id = None
        self.last_updated = datetime.utcnow()

    def mark_reserved(self):
        """Mark slot as reserved"""
        self.is_reserved = True
        self.last_updated = datetime.utcnow()
