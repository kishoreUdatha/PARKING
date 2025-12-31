from datetime import datetime
from app.extensions import db


class Vehicle(db.Model):
    """Vehicle model for tracking parked vehicles"""

    __tablename__ = 'vehicles'

    id = db.Column(db.Integer, primary_key=True)
    license_plate = db.Column(db.String(20), unique=True, nullable=False, index=True)
    entry_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    exit_time = db.Column(db.DateTime, nullable=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slots.id'), nullable=True)
    entry_image_path = db.Column(db.String(255), nullable=True)
    exit_image_path = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='active')  # active, exited, reserved
    vehicle_type = db.Column(db.String(20), default='car')  # car, bike, truck
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    slot = db.relationship('ParkingSlot', back_populates='current_vehicle')
    transactions = db.relationship('Transaction', back_populates='vehicle', cascade='all, delete-orphan')
    reservations = db.relationship('Reservation', back_populates='vehicle', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Vehicle {self.license_plate}>'

    def to_dict(self):
        """Convert vehicle to dictionary"""
        return {
            'id': self.id,
            'license_plate': self.license_plate,
            'entry_time': self.entry_time.isoformat() if self.entry_time else None,
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
            'slot_id': self.slot_id,
            'slot_number': self.slot.slot_number if self.slot else None,
            'entry_image_path': self.entry_image_path,
            'exit_image_path': self.exit_image_path,
            'status': self.status,
            'vehicle_type': self.vehicle_type,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    @property
    def duration_minutes(self):
        """Calculate parking duration in minutes"""
        if self.exit_time:
            delta = self.exit_time - self.entry_time
        else:
            delta = datetime.utcnow() - self.entry_time
        return delta.total_seconds() / 60

    @property
    def is_active(self):
        """Check if vehicle is currently parked"""
        return self.status == 'active' and self.exit_time is None
