from datetime import datetime, timedelta
from app.extensions import db


class Reservation(db.Model):
    """Reservation model for managing slot reservations"""

    __tablename__ = 'reservations'

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slots.id'), nullable=False)
    user_phone = db.Column(db.String(15), nullable=True)
    user_email = db.Column(db.String(100), nullable=True)
    reservation_time = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='active')  # active, expired, fulfilled, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vehicle = db.relationship('Vehicle', back_populates='reservations')
    slot = db.relationship('ParkingSlot', back_populates='reservations')

    def __repr__(self):
        return f'<Reservation {self.id} - Slot {self.slot_id}>'

    def __init__(self, **kwargs):
        """Initialize reservation with expiry time"""
        super(Reservation, self).__init__(**kwargs)
        if not self.expiry_time:
            # Default to 10 minutes from now
            from config.config import Config
            hold_minutes = Config.RESERVATION_HOLD_MINUTES
            self.expiry_time = datetime.utcnow() + timedelta(minutes=hold_minutes)

    def to_dict(self):
        """Convert reservation to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'slot_id': self.slot_id,
            'slot_number': self.slot.slot_number if self.slot else None,
            'user_phone': self.user_phone,
            'user_email': self.user_email,
            'reservation_time': self.reservation_time.isoformat(),
            'expiry_time': self.expiry_time.isoformat(),
            'status': self.status,
            'is_expired': self.is_expired,
            'time_remaining': self.time_remaining_seconds,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    @property
    def is_expired(self):
        """Check if reservation has expired"""
        return datetime.utcnow() > self.expiry_time and self.status == 'active'

    @property
    def time_remaining_seconds(self):
        """Get time remaining in seconds"""
        if self.is_expired or self.status != 'active':
            return 0
        delta = self.expiry_time - datetime.utcnow()
        return max(0, int(delta.total_seconds()))

    def cancel(self):
        """Cancel the reservation"""
        self.status = 'cancelled'
        self.updated_at = datetime.utcnow()

    def fulfill(self):
        """Mark reservation as fulfilled"""
        self.status = 'fulfilled'
        self.updated_at = datetime.utcnow()

    def expire(self):
        """Mark reservation as expired"""
        self.status = 'expired'
        self.updated_at = datetime.utcnow()
