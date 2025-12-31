from flask import request, jsonify
from datetime import datetime
from app.routes import api_bp
from app.models import Vehicle, ParkingSlot
from app.extensions import db
from config.config import Config
import os


@api_bp.route('/entry', methods=['POST'])
def vehicle_entry():
    """Handle vehicle entry"""
    try:
        data = request.get_json()
        license_plate = data.get('license_plate')
        image_path = data.get('image_path')

        if not license_plate:
            return jsonify({'error': 'License plate is required'}), 400

        # Check if vehicle already exists and is active
        existing_vehicle = Vehicle.query.filter_by(
            license_plate=license_plate,
            status='active'
        ).first()

        if existing_vehicle:
            return jsonify({
                'error': 'Vehicle already in parking lot',
                'vehicle': existing_vehicle.to_dict()
            }), 400

        # Find available slot
        available_slot = ParkingSlot.query.filter_by(
            is_occupied=False,
            is_reserved=False
        ).first()

        if not available_slot:
            return jsonify({'error': 'No available parking slots'}), 400

        # Create new vehicle entry
        vehicle = Vehicle(
            license_plate=license_plate,
            entry_time=datetime.utcnow(),
            entry_image_path=image_path,
            status='active'
        )

        db.session.add(vehicle)
        db.session.flush()  # Get vehicle ID

        # Assign slot
        available_slot.mark_occupied(vehicle.id)
        vehicle.slot_id = available_slot.id

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Vehicle entered successfully. Assigned to slot {available_slot.slot_number}',
            'vehicle': vehicle.to_dict(),
            'slot': available_slot.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/exit', methods=['POST'])
def vehicle_exit():
    """Handle vehicle exit and generate bill"""
    try:
        data = request.get_json()
        license_plate = data.get('license_plate')
        image_path = data.get('image_path')
        payment_method = data.get('payment_method', 'cash')

        if not license_plate:
            return jsonify({'error': 'License plate is required'}), 400

        # Find active vehicle
        vehicle = Vehicle.query.filter_by(
            license_plate=license_plate,
            status='active'
        ).first()

        if not vehicle:
            return jsonify({'error': 'Vehicle not found in parking lot'}), 404

        # Import here to avoid circular imports
        from app.models.transaction import Transaction
        from app.services.billing_service import BillingService

        # Calculate charges
        exit_time = datetime.utcnow()
        charges = BillingService.calculate_parking_charges(vehicle.entry_time, exit_time)

        # Create transaction
        transaction = Transaction(
            vehicle_id=vehicle.id,
            entry_time=vehicle.entry_time,
            exit_time=exit_time,
            duration_minutes=charges['duration_minutes'],
            base_charge=charges['base_charge'],
            hourly_charge=charges['hourly_charge'],
            total_amount=charges['total_amount'],
            grace_period_applied=charges['grace_period_applied'],
            payment_status='completed',
            payment_method=payment_method
        )

        db.session.add(transaction)
        db.session.flush()  # Get transaction ID

        # Generate PDF receipt
        receipt_path = BillingService.generate_receipt_pdf(transaction)
        transaction.receipt_path = receipt_path

        # Update vehicle
        vehicle.exit_time = exit_time
        vehicle.exit_image_path = image_path
        vehicle.status = 'exited'

        # Free up the slot
        if vehicle.slot:
            vehicle.slot.mark_available()

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Vehicle exit processed successfully',
            'vehicle': vehicle.to_dict(),
            'transaction': transaction.to_dict(),
            'receipt_path': receipt_path
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/vehicles', methods=['GET'])
def get_vehicles():
    """Get all vehicles with optional filters"""
    try:
        status = request.args.get('status')  # active, exited, all

        query = Vehicle.query

        if status and status != 'all':
            query = query.filter_by(status=status)

        vehicles = query.order_by(Vehicle.entry_time.desc()).all()

        return jsonify({
            'success': True,
            'count': len(vehicles),
            'vehicles': [v.to_dict() for v in vehicles]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/vehicles/<int:vehicle_id>', methods=['GET'])
def get_vehicle(vehicle_id):
    """Get vehicle details by ID"""
    try:
        vehicle = Vehicle.query.get_or_404(vehicle_id)

        return jsonify({
            'success': True,
            'vehicle': vehicle.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/vehicles/plate/<license_plate>', methods=['GET'])
def get_vehicle_by_plate(license_plate):
    """Get vehicle details by license plate"""
    try:
        vehicle = Vehicle.query.filter_by(license_plate=license_plate).first()

        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404

        return jsonify({
            'success': True,
            'vehicle': vehicle.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
