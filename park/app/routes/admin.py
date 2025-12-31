from flask import request, jsonify
from app.routes import api_bp
from app.models import Vehicle, ParkingSlot, Reservation, Transaction
from app.extensions import db
from datetime import datetime


@api_bp.route('/admin/dashboard', methods=['GET'])
def get_dashboard_stats():
    """Get comprehensive dashboard statistics"""
    try:
        # Vehicle statistics
        total_vehicles = Vehicle.query.count()
        active_vehicles = Vehicle.query.filter_by(status='active').count()
        exited_vehicles = Vehicle.query.filter_by(status='exited').count()

        # Slot statistics
        total_slots = ParkingSlot.query.count()
        occupied_slots = ParkingSlot.query.filter_by(is_occupied=True).count()
        reserved_slots = ParkingSlot.query.filter_by(is_reserved=True).count()
        available_slots = total_slots - occupied_slots - reserved_slots

        # Reservation statistics
        active_reservations = Reservation.query.filter_by(status='active').count()
        total_reservations = Reservation.query.count()

        # Transaction statistics (today)
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_transactions = Transaction.query.filter(
            Transaction.created_at >= today
        ).all()

        today_revenue = sum(t.total_amount for t in today_transactions)

        # All-time revenue
        all_transactions = Transaction.query.filter_by(payment_status='completed').all()
        total_revenue = sum(t.total_amount for t in all_transactions)

        return jsonify({
            'success': True,
            'timestamp': datetime.utcnow().isoformat(),
            'vehicles': {
                'total': total_vehicles,
                'active': active_vehicles,
                'exited': exited_vehicles
            },
            'slots': {
                'total': total_slots,
                'occupied': occupied_slots,
                'reserved': reserved_slots,
                'available': available_slots,
                'occupancy_rate': round((occupied_slots / total_slots * 100) if total_slots > 0 else 0, 2)
            },
            'reservations': {
                'active': active_reservations,
                'total': total_reservations
            },
            'revenue': {
                'today': round(today_revenue, 2),
                'total': round(total_revenue, 2),
                'transactions_today': len(today_transactions),
                'transactions_total': len(all_transactions)
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/admin/reset-database', methods=['POST'])
def reset_database():
    """Reset database (DANGEROUS - use with caution)"""
    try:
        # This should be protected with authentication in production
        confirm = request.get_json().get('confirm', False)

        if not confirm:
            return jsonify({'error': 'Confirmation required'}), 400

        # Delete all records
        Transaction.query.delete()
        Reservation.query.delete()
        Vehicle.query.delete()
        ParkingSlot.query.delete()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Database reset successfully'
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/admin/init-slots', methods=['POST'])
def initialize_slots():
    """Initialize parking slots from configuration"""
    try:
        import json
        from config.config import Config

        # Load slots configuration
        with open(Config.PARKING_SLOTS_CONFIG, 'r') as f:
            config = json.load(f)

        slots_data = config.get('slots', [])

        created_count = 0
        updated_count = 0

        for slot_data in slots_data:
            slot_id = slot_data.get('id')
            slot_number = f"{slot_data.get('zone')}{slot_id}"
            zone = slot_data.get('zone')
            slot_type = slot_data.get('type')
            coordinates = json.dumps(slot_data.get('coordinates'))

            # Check if slot already exists
            existing_slot = ParkingSlot.query.filter_by(slot_number=slot_number).first()

            if existing_slot:
                # Update existing slot
                existing_slot.zone = zone
                existing_slot.slot_type = slot_type
                existing_slot.coordinates = coordinates
                updated_count += 1
            else:
                # Create new slot
                new_slot = ParkingSlot(
                    slot_number=slot_number,
                    zone=zone,
                    slot_type=slot_type,
                    coordinates=coordinates,
                    is_occupied=False,
                    is_reserved=False
                )
                db.session.add(new_slot)
                created_count += 1

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Initialized {created_count} new slots, updated {updated_count} existing slots',
            'created': created_count,
            'updated': updated_count
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/admin/camera-status', methods=['GET'])
def get_camera_status():
    """Get camera service status"""
    try:
        from app import camera_service

        if camera_service:
            status = camera_service.get_status()
            return jsonify({
                'success': True,
                'camera_service': status
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Camera service not initialized'
            }), 503

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/admin/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))

        return jsonify({
            'success': True,
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'database': 'connected'
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'status': 'unhealthy',
            'error': str(e)
        }), 500
