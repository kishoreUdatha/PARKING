from flask import request, jsonify
from app.routes import api_bp
from app.models import ParkingSlot
from app.extensions import db


@api_bp.route('/slots', methods=['GET'])
def get_all_slots():
    """Get all parking slots with status"""
    try:
        zone = request.args.get('zone')  # Filter by zone (A, B, C, D, E)
        status = request.args.get('status')  # available, occupied, reserved

        query = ParkingSlot.query

        if zone:
            query = query.filter_by(zone=zone.upper())

        if status:
            if status == 'available':
                query = query.filter_by(is_occupied=False, is_reserved=False)
            elif status == 'occupied':
                query = query.filter_by(is_occupied=True)
            elif status == 'reserved':
                query = query.filter_by(is_reserved=True)

        slots = query.order_by(ParkingSlot.slot_number).all()

        # Calculate summary statistics
        total_slots = len(slots)
        occupied_slots = sum(1 for s in slots if s.is_occupied)
        reserved_slots = sum(1 for s in slots if s.is_reserved)
        available_slots = sum(1 for s in slots if s.is_available)

        return jsonify({
            'success': True,
            'summary': {
                'total': total_slots,
                'occupied': occupied_slots,
                'reserved': reserved_slots,
                'available': available_slots,
                'occupancy_rate': round((occupied_slots / total_slots * 100) if total_slots > 0 else 0, 2)
            },
            'slots': [slot.to_dict() for slot in slots]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/slots/<int:slot_id>', methods=['GET'])
def get_slot(slot_id):
    """Get specific slot details"""
    try:
        slot = ParkingSlot.query.get_or_404(slot_id)

        return jsonify({
            'success': True,
            'slot': slot.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/slots/available', methods=['GET'])
def get_available_slots():
    """Get all available slots"""
    try:
        slot_type = request.args.get('type')  # regular, handicap, electric
        zone = request.args.get('zone')

        query = ParkingSlot.query.filter_by(is_occupied=False, is_reserved=False)

        if slot_type:
            query = query.filter_by(slot_type=slot_type)

        if zone:
            query = query.filter_by(zone=zone.upper())

        available_slots = query.order_by(ParkingSlot.slot_number).all()

        return jsonify({
            'success': True,
            'count': len(available_slots),
            'slots': [slot.to_dict() for slot in available_slots]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/slots/summary', methods=['GET'])
def get_slots_summary():
    """Get parking lot summary statistics"""
    try:
        # Get all slots
        all_slots = ParkingSlot.query.all()

        # Calculate statistics by zone
        zones = {}
        for slot in all_slots:
            if slot.zone not in zones:
                zones[slot.zone] = {
                    'total': 0,
                    'occupied': 0,
                    'reserved': 0,
                    'available': 0
                }

            zones[slot.zone]['total'] += 1
            if slot.is_occupied:
                zones[slot.zone]['occupied'] += 1
            elif slot.is_reserved:
                zones[slot.zone]['reserved'] += 1
            else:
                zones[slot.zone]['available'] += 1

        # Calculate overall statistics
        total_slots = len(all_slots)
        occupied_slots = sum(1 for s in all_slots if s.is_occupied)
        reserved_slots = sum(1 for s in all_slots if s.is_reserved)
        available_slots = sum(1 for s in all_slots if s.is_available)

        # Statistics by type
        slot_types = {}
        for slot in all_slots:
            if slot.slot_type not in slot_types:
                slot_types[slot.slot_type] = {
                    'total': 0,
                    'occupied': 0,
                    'available': 0
                }

            slot_types[slot.slot_type]['total'] += 1
            if slot.is_occupied:
                slot_types[slot.slot_type]['occupied'] += 1
            elif slot.is_available:
                slot_types[slot.slot_type]['available'] += 1

        return jsonify({
            'success': True,
            'overall': {
                'total': total_slots,
                'occupied': occupied_slots,
                'reserved': reserved_slots,
                'available': available_slots,
                'occupancy_rate': round((occupied_slots / total_slots * 100) if total_slots > 0 else 0, 2)
            },
            'by_zone': zones,
            'by_type': slot_types
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/slots/<int:slot_id>/update', methods=['PUT'])
def update_slot_status(slot_id):
    """Manually update slot status (admin function)"""
    try:
        slot = ParkingSlot.query.get_or_404(slot_id)
        data = request.get_json()

        is_occupied = data.get('is_occupied')
        is_reserved = data.get('is_reserved')

        if is_occupied is not None:
            slot.is_occupied = is_occupied

        if is_reserved is not None:
            slot.is_reserved = is_reserved

        if not is_occupied and not is_reserved:
            slot.mark_available()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Slot status updated successfully',
            'slot': slot.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
