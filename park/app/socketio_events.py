from flask_socketio import emit, join_room, leave_room
from app.extensions import socketio, db
from app.models import ParkingSlot, Vehicle, Reservation
from datetime import datetime


@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print(f'Client connected: {datetime.utcnow()}')
    emit('connection_response', {
        'status': 'connected',
        'message': 'Connected to Smart Parking System',
        'timestamp': datetime.utcnow().isoformat()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print(f'Client disconnected: {datetime.utcnow()}')


@socketio.on('join_dashboard')
def handle_join_dashboard():
    """Client joins dashboard room for real-time updates"""
    join_room('dashboard')
    print('Client joined dashboard room')

    # Send current status on join
    try:
        slots = ParkingSlot.query.all()
        active_vehicles = Vehicle.query.filter_by(status='active').count()
        available_slots = sum(1 for s in slots if s.is_available)

        emit('dashboard_status', {
            'total_slots': len(slots),
            'available_slots': available_slots,
            'active_vehicles': active_vehicles,
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        print(f'Error sending dashboard status: {e}')


@socketio.on('leave_dashboard')
def handle_leave_dashboard():
    """Client leaves dashboard room"""
    leave_room('dashboard')
    print('Client left dashboard room')


@socketio.on('request_slot_status')
def handle_request_slot_status():
    """Client requests current slot status"""
    try:
        slots = ParkingSlot.query.order_by(ParkingSlot.slot_number).all()

        slots_data = [slot.to_dict() for slot in slots]

        # Calculate summary
        total = len(slots)
        occupied = sum(1 for s in slots if s.is_occupied)
        reserved = sum(1 for s in slots if s.is_reserved)
        available = sum(1 for s in slots if s.is_available)

        emit('slot_status_response', {
            'success': True,
            'slots': slots_data,
            'summary': {
                'total': total,
                'occupied': occupied,
                'reserved': reserved,
                'available': available,
                'occupancy_rate': round((occupied / total * 100) if total > 0 else 0, 2)
            },
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('request_vehicle_status')
def handle_request_vehicle_status():
    """Client requests current active vehicles"""
    try:
        vehicles = Vehicle.query.filter_by(status='active').all()

        vehicles_data = [vehicle.to_dict() for vehicle in vehicles]

        emit('vehicle_status_response', {
            'success': True,
            'count': len(vehicles),
            'vehicles': vehicles_data,
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('request_reservations')
def handle_request_reservations():
    """Client requests active reservations"""
    try:
        reservations = Reservation.query.filter_by(status='active').all()

        reservations_data = [r.to_dict() for r in reservations]

        emit('reservations_response', {
            'success': True,
            'count': len(reservations),
            'reservations': reservations_data,
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        emit('error', {'message': str(e)})


def emit_vehicle_entry(vehicle_data):
    """Emit vehicle entry event to all dashboard clients"""
    socketio.emit('vehicle_entry_detected', vehicle_data, room='dashboard')


def emit_vehicle_exit(vehicle_data):
    """Emit vehicle exit event to all dashboard clients"""
    socketio.emit('vehicle_exit_detected', vehicle_data, room='dashboard')


def emit_slot_update(slot_data):
    """Emit slot status update to all dashboard clients"""
    socketio.emit('slot_updated', slot_data, room='dashboard')


def emit_reservation_created(reservation_data):
    """Emit reservation created event"""
    socketio.emit('reservation_created', reservation_data, room='dashboard')


def emit_reservation_expired(reservation_data):
    """Emit reservation expired event"""
    socketio.emit('reservation_expired', reservation_data, room='dashboard')
