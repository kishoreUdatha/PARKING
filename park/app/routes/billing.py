from flask import request, jsonify, send_file
from datetime import datetime, timedelta
from app.routes import api_bp
from app.models import Transaction, Vehicle
from app.extensions import db
from app.services.billing_service import BillingService
import os


@api_bp.route('/billing/pricing', methods=['GET'])
def get_pricing():
    """Get current pricing information"""
    try:
        pricing = BillingService.get_pricing_info()

        return jsonify({
            'success': True,
            'pricing': pricing
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/calculate', methods=['POST'])
def calculate_charges():
    """Calculate parking charges without creating transaction"""
    try:
        data = request.get_json()
        license_plate = data.get('license_plate')
        entry_time_str = data.get('entry_time')
        exit_time_str = data.get('exit_time')

        # If license plate provided, get vehicle's entry time
        if license_plate:
            vehicle = Vehicle.query.filter_by(license_plate=license_plate, status='active').first()
            if not vehicle:
                return jsonify({'error': 'Vehicle not found or not active'}), 404

            entry_time = vehicle.entry_time
            exit_time = datetime.utcnow() if not exit_time_str else datetime.fromisoformat(exit_time_str)

        # Otherwise use provided times
        elif entry_time_str and exit_time_str:
            entry_time = datetime.fromisoformat(entry_time_str)
            exit_time = datetime.fromisoformat(exit_time_str)

        else:
            return jsonify({'error': 'Either license_plate or both entry_time and exit_time required'}), 400

        # Calculate charges
        charges = BillingService.calculate_parking_charges(entry_time, exit_time)

        return jsonify({
            'success': True,
            'entry_time': entry_time.isoformat(),
            'exit_time': exit_time.isoformat(),
            'charges': charges
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/transactions', methods=['GET'])
def get_transactions():
    """Get all transactions with optional filters"""
    try:
        status = request.args.get('status')  # pending, completed, failed
        license_plate = request.args.get('license_plate')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = request.args.get('limit', type=int, default=100)

        query = Transaction.query

        if status:
            query = query.filter_by(payment_status=status)

        if license_plate:
            query = query.join(Vehicle).filter(Vehicle.license_plate == license_plate)

        if start_date:
            start = datetime.fromisoformat(start_date)
            query = query.filter(Transaction.created_at >= start)

        if end_date:
            end = datetime.fromisoformat(end_date)
            query = query.filter(Transaction.created_at <= end)

        transactions = query.order_by(Transaction.created_at.desc()).limit(limit).all()

        # Calculate total revenue
        total_revenue = sum(t.total_amount for t in transactions)

        return jsonify({
            'success': True,
            'count': len(transactions),
            'total_revenue': round(total_revenue, 2),
            'transactions': [t.to_dict() for t in transactions]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/transactions/<int:transaction_id>', methods=['GET'])
def get_transaction(transaction_id):
    """Get specific transaction details"""
    try:
        transaction = Transaction.query.get_or_404(transaction_id)

        return jsonify({
            'success': True,
            'transaction': transaction.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/transactions/<int:transaction_id>/receipt', methods=['GET'])
def get_receipt(transaction_id):
    """Get or regenerate receipt PDF"""
    try:
        transaction = Transaction.query.get_or_404(transaction_id)

        # Check if receipt exists
        if transaction.receipt_path and os.path.exists(transaction.receipt_path):
            return send_file(
                transaction.receipt_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f'receipt_{transaction.id}.pdf'
            )
        else:
            # Regenerate receipt
            receipt_path = BillingService.generate_receipt_pdf(transaction)
            transaction.receipt_path = receipt_path
            db.session.commit()

            return send_file(
                receipt_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f'receipt_{transaction.id}.pdf'
            )

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/revenue', methods=['GET'])
def get_revenue_summary():
    """Get revenue summary statistics"""
    try:
        period = request.args.get('period', 'today')  # today, week, month, year, all

        query = Transaction.query.filter_by(payment_status='completed')

        now = datetime.utcnow()

        if period == 'today':
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            query = query.filter(Transaction.created_at >= start_date)
            period_label = 'Today'

        elif period == 'week':
            start_date = now - timedelta(days=7)
            query = query.filter(Transaction.created_at >= start_date)
            period_label = 'Last 7 days'

        elif period == 'month':
            start_date = now - timedelta(days=30)
            query = query.filter(Transaction.created_at >= start_date)
            period_label = 'Last 30 days'

        elif period == 'year':
            start_date = now - timedelta(days=365)
            query = query.filter(Transaction.created_at >= start_date)
            period_label = 'Last 365 days'

        else:  # all
            start_date = None
            period_label = 'All time'

        transactions = query.all()

        total_revenue = sum(t.total_amount for t in transactions)
        total_transactions = len(transactions)
        average_transaction = total_revenue / total_transactions if total_transactions > 0 else 0

        # Calculate by payment method
        payment_methods = {}
        for t in transactions:
            method = t.payment_method or 'unknown'
            if method not in payment_methods:
                payment_methods[method] = {'count': 0, 'revenue': 0}
            payment_methods[method]['count'] += 1
            payment_methods[method]['revenue'] += t.total_amount

        return jsonify({
            'success': True,
            'period': period_label,
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': now.isoformat(),
            'summary': {
                'total_revenue': round(total_revenue, 2),
                'total_transactions': total_transactions,
                'average_transaction': round(average_transaction, 2)
            },
            'by_payment_method': payment_methods
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/billing/transactions/<int:transaction_id>/update-payment', methods=['PUT'])
def update_payment_status(transaction_id):
    """Update payment status of a transaction"""
    try:
        transaction = Transaction.query.get_or_404(transaction_id)
        data = request.get_json()

        payment_status = data.get('payment_status')
        payment_method = data.get('payment_method')

        if payment_status:
            transaction.payment_status = payment_status

        if payment_method:
            transaction.payment_method = payment_method

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Payment status updated successfully',
            'transaction': transaction.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
