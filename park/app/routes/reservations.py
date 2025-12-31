from flask import request, jsonify
from datetime import datetime, timedelta
from app.routes import api_bp
from app.models import Reservation, ParkingSlot, Vehicle
from app.extensions import db
from config.config import Config


@api_bp.route('/reservations', methods=['POST'])
def create_reservation():
    """Create a new parking slot reservation"""
    try:
        data = request.get_json()
        license_plate = data.get('license_plate')
        user_phone = data.get('user_phone')
        user_email = data.get('user_email')
        slot_id = data.get('slot_id')  # Optional: specific slot request
        slot_type = data.get('slot_type')  # Optional: regular, handicap, electric

        if not license_plate:
            return jsonify({'error': 'License plate is required'}), 400

        # Check if vehicle already has active reservation
        existing_reservation = Reservation.query.join(Vehicle).filter(
            Vehicle.license_plate == license_plate,
            Reservation.status == 'active'
        ).first()

        if existing_reservation:
            return jsonify({
                'error': 'Vehicle already has an active reservation',
                'reservation': existing_reservation.to_dict()
            }), 400

        # Find or create vehicle
        vehicle = Vehicle.query.filter_by(license_plate=license_plate).first()
        if not vehicle:
            vehicle = Vehicle(
                license_plate=license_plate,
                status='reserved'
            )
            db.session.add(vehicle)
            db.session.flush()

        # Find available slot
        if slot_id:
            slot = ParkingSlot.query.get(slot_id)
            if not slot:
                return jsonify({'error': 'Slot not found'}), 404
            if not slot.is_available:
                return jsonify({'error': 'Slot is not available'}), 400
        else:
            # Find any available slot
            query = ParkingSlot.query.filter_by(is_occupied=False, is_reserved=False)
            if slot_type:
                query = query.filter_by(slot_type=slot_type)

            slot = query.first()

            if not slot:
                return jsonify({'error': 'No available slots found'}), 404

        # Create reservation
        reservation = Reservation(
            vehicle_id=vehicle.id,
            slot_id=slot.id,
            user_phone=user_phone,
            user_email=user_email,
            status='active'
        )

        db.session.add(reservation)

        # Mark slot as reserved
        slot.mark_reserved()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Slot {slot.slot_number} reserved successfully for {Config.RESERVATION_HOLD_MINUTES} minutes',
            'reservation': reservation.to_dict(),
            'slot': slot.to_dict(),
            'expires_in_seconds': reservation.time_remaining_seconds
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/reservations', methods=['GET'])
def get_reservations():
    """Get all reservations with optional filters"""
    try:
        status = request.args.get('status')  # active, expired, fulfilled, cancelled
        license_plate = request.args.get('license_plate')

        query = Reservation.query

        if status:
            query = query.filter_by(status=status)

        if license_plate:
            query = query.join(Vehicle).filter(Vehicle.license_plate == license_plate)

        reservations = query.order_by(Reservation.reservation_time.desc()).all()

        return jsonify({
            'success': True,
            'count': len(reservations),
            'reservations': [r.to_dict() for r in reservations]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/reservations/<int:reservation_id>', methods=['GET'])
def get_reservation(reservation_id):
    """Get specific reservation details"""
    try:
        reservation = Reservation.query.get_or_404(reservation_id)

        # Check if expired and update status
        if reservation.is_expired and reservation.status == 'active':
            reservation.expire()
            if reservation.slot:
                reservation.slot.mark_available()
            db.session.commit()

        return jsonify({
            'success': True,
            'reservation': reservation.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/reservations/<int:reservation_id>/cancel', methods=['POST'])
def cancel_reservation(reservation_id):
    """Cancel a reservation"""
    try:
        reservation = Reservation.query.get_or_404(reservation_id)

        if reservation.status != 'active':
            return jsonify({'error': f'Cannot cancel reservation with status: {reservation.status}'}), 400

        # Cancel reservation
        reservation.cancel()

        # Free up the slot
        if reservation.slot:
            reservation.slot.mark_available()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Reservation cancelled successfully',
            'reservation': reservation.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/reservations/<int:reservation_id>/fulfill', methods=['POST'])
def fulfill_reservation(reservation_id):
    """Fulfill a reservation when vehicle arrives"""
    try:
        reservation = Reservation.query.get_or_404(reservation_id)

        if reservation.status != 'active':
            return jsonify({'error': f'Cannot fulfill reservation with status: {reservation.status}'}), 400

        if reservation.is_expired:
            reservation.expire()
            if reservation.slot:
                reservation.slot.mark_available()
            db.session.commit()
            return jsonify({'error': 'Reservation has expired'}), 400

        # Mark reservation as fulfilled
        reservation.fulfill()

        # Update slot to occupied
        if reservation.slot:
            reservation.slot.mark_occupied(reservation.vehicle_id)

        # Update vehicle
        if reservation.vehicle:
            reservation.vehicle.entry_time = datetime.utcnow()
            reservation.vehicle.slot_id = reservation.slot_id
            reservation.vehicle.status = 'active'

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Reservation fulfilled successfully',
            'reservation': reservation.to_dict(),
            'vehicle': reservation.vehicle.to_dict() if reservation.vehicle else None
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/reservations/cleanup-expired', methods=['POST'])
def cleanup_expired_reservations():
    """Cleanup all expired reservations (background task)"""
    try:
        expired_reservations = Reservation.query.filter_by(status='active').all()

        cleaned_count = 0
        for reservation in expired_reservations:
            if reservation.is_expired:
                reservation.expire()
                if reservation.slot:
                    reservation.slot.mark_available()
                cleaned_count += 1

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Cleaned up {cleaned_count} expired reservations',
            'count': cleaned_count
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
