from datetime import datetime
from app.extensions import db


class Transaction(db.Model):
    """Transaction model for billing and payments"""

    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    entry_time = db.Column(db.DateTime, nullable=False)
    exit_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    base_charge = db.Column(db.Float, default=0)
    hourly_charge = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, nullable=False)
    grace_period_applied = db.Column(db.Boolean, default=False)
    payment_status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    payment_method = db.Column(db.String(20), nullable=True)  # cash, card, upi
    receipt_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vehicle = db.relationship('Vehicle', back_populates='transactions')

    def __repr__(self):
        return f'<Transaction {self.id} - Vehicle {self.vehicle_id} - ₹{self.total_amount}>'

    def to_dict(self):
        """Convert transaction to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_license_plate': self.vehicle.license_plate if self.vehicle else None,
            'entry_time': self.entry_time.isoformat(),
            'exit_time': self.exit_time.isoformat(),
            'duration_minutes': self.duration_minutes,
            'duration_hours': round(self.duration_minutes / 60, 2),
            'base_charge': self.base_charge,
            'hourly_charge': self.hourly_charge,
            'total_amount': self.total_amount,
            'grace_period_applied': self.grace_period_applied,
            'payment_status': self.payment_status,
            'payment_method': self.payment_method,
            'receipt_path': self.receipt_path,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    @staticmethod
    def calculate_charges(entry_time, exit_time, grace_period_minutes=15):
        """
        Calculate parking charges based on duration
        Returns: (total_amount, base_charge, hourly_charge, duration_minutes, grace_applied)
        """
        from config.config import Config

        # Calculate duration
        duration = exit_time - entry_time
        duration_minutes = duration.total_seconds() / 60

        # Apply grace period
        grace_applied = False
        if duration_minutes <= grace_period_minutes:
            return 0, 0, 0, int(duration_minutes), True

        # Subtract grace period
        billable_minutes = duration_minutes - grace_period_minutes
        billable_hours = billable_minutes / 60

        # Calculate charges
        base_charge = Config.BASE_RATE

        if billable_hours <= 1:
            # First hour or less
            hourly_charge = Config.HOURLY_RATE * billable_hours
        elif billable_hours <= 24:
            # Up to 24 hours
            hourly_charge = Config.HOURLY_RATE * billable_hours
        else:
            # Multiple days
            days = int(billable_hours / 24)
            remaining_hours = billable_hours % 24
            hourly_charge = (days * Config.DAILY_RATE) + (remaining_hours * Config.HOURLY_RATE)

        total_amount = base_charge + hourly_charge

        # Apply daily maximum cap
        days_count = max(1, int(billable_hours / 24) + 1)
        max_charge = days_count * Config.MAX_DAILY_CHARGE
        total_amount = min(total_amount, max_charge)

        return (
            round(total_amount, 2),
            round(base_charge, 2),
            round(hourly_charge, 2),
            int(duration_minutes),
            False
        )

    def mark_paid(self, payment_method='cash'):
        """Mark transaction as paid"""
        self.payment_status = 'completed'
        self.payment_method = payment_method
        self.updated_at = datetime.utcnow()
