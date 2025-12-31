from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
import os
from config.config import Config


class BillingService:
    """Service for calculating charges and generating receipts"""

    @staticmethod
    def calculate_parking_charges(entry_time, exit_time):
        """
        Calculate parking charges based on duration
        Returns: dict with charge breakdown
        """
        # Calculate duration
        duration = exit_time - entry_time
        duration_minutes = duration.total_seconds() / 60

        # Apply grace period
        grace_applied = False
        if duration_minutes <= Config.GRACE_PERIOD_MINUTES:
            return {
                'duration_minutes': int(duration_minutes),
                'duration_hours': round(duration_minutes / 60, 2),
                'base_charge': 0,
                'hourly_charge': 0,
                'total_amount': 0,
                'grace_period_applied': True,
                'breakdown': f"Grace period applied ({Config.GRACE_PERIOD_MINUTES} minutes)"
            }

        # Subtract grace period
        billable_minutes = duration_minutes - Config.GRACE_PERIOD_MINUTES
        billable_hours = billable_minutes / 60

        # Calculate charges
        base_charge = Config.BASE_RATE
        hourly_charge = 0
        breakdown = []

        breakdown.append(f"Base Entry Fee: ₹{base_charge}")

        if billable_hours <= 1:
            # First hour or less
            hourly_charge = Config.HOURLY_RATE * billable_hours
            breakdown.append(f"Duration: {billable_hours:.2f} hours @ ₹{Config.HOURLY_RATE}/hour")

        elif billable_hours <= 24:
            # Up to 24 hours
            hourly_charge = Config.HOURLY_RATE * billable_hours
            breakdown.append(f"Duration: {billable_hours:.2f} hours @ ₹{Config.HOURLY_RATE}/hour")

        else:
            # Multiple days
            days = int(billable_hours / 24)
            remaining_hours = billable_hours % 24

            daily_charge = days * Config.DAILY_RATE
            remaining_charge = remaining_hours * Config.HOURLY_RATE
            hourly_charge = daily_charge + remaining_charge

            breakdown.append(f"Days: {days} @ ₹{Config.DAILY_RATE}/day")
            if remaining_hours > 0:
                breakdown.append(f"Additional: {remaining_hours:.2f} hours @ ₹{Config.HOURLY_RATE}/hour")

        total_amount = base_charge + hourly_charge

        # Apply daily maximum cap
        days_count = max(1, int(billable_hours / 24) + 1)
        max_charge = days_count * Config.MAX_DAILY_CHARGE

        if total_amount > max_charge:
            breakdown.append(f"Daily cap applied: ₹{max_charge}")
            total_amount = max_charge

        return {
            'duration_minutes': int(duration_minutes),
            'duration_hours': round(duration_minutes / 60, 2),
            'billable_hours': round(billable_hours, 2),
            'base_charge': round(base_charge, 2),
            'hourly_charge': round(hourly_charge, 2),
            'total_amount': round(total_amount, 2),
            'grace_period_applied': False,
            'breakdown': ' | '.join(breakdown)
        }

    @staticmethod
    def generate_receipt_pdf(transaction, output_path=None):
        """
        Generate PDF receipt for parking transaction
        Returns: path to generated PDF
        """
        if not output_path:
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(
                Config.UPLOADS_DIR,
                f"receipt_{transaction.id}_{timestamp}.pdf"
            )

        # Ensure directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Create PDF document
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        elements = []

        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a237e'),
            alignment=TA_CENTER,
            spaceAfter=30
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#283593'),
            spaceAfter=12
        )

        normal_style = styles['Normal']
        normal_style.fontSize = 11

        # Title
        title = Paragraph("SMART PARKING SYSTEM", title_style)
        elements.append(title)

        subtitle = Paragraph("PARKING RECEIPT", heading_style)
        elements.append(subtitle)
        elements.append(Spacer(1, 0.2 * inch))

        # Receipt Information
        receipt_data = [
            ['Receipt Number:', f"#{transaction.id}"],
            ['Date:', transaction.created_at.strftime('%d/%m/%Y %I:%M %p')],
            ['License Plate:', transaction.vehicle.license_plate if transaction.vehicle else 'N/A'],
        ]

        receipt_table = Table(receipt_data, colWidths=[2.5 * inch, 3.5 * inch])
        receipt_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(receipt_table)
        elements.append(Spacer(1, 0.3 * inch))

        # Parking Details
        elements.append(Paragraph("Parking Details", heading_style))

        parking_data = [
            ['Entry Time:', transaction.entry_time.strftime('%d/%m/%Y %I:%M %p')],
            ['Exit Time:', transaction.exit_time.strftime('%d/%m/%Y %I:%M %p')],
            ['Duration:', f"{transaction.duration_minutes} minutes ({transaction.duration_minutes // 60}h {transaction.duration_minutes % 60}m)"],
        ]

        parking_table = Table(parking_data, colWidths=[2.5 * inch, 3.5 * inch])
        parking_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(parking_table)
        elements.append(Spacer(1, 0.3 * inch))

        # Charges
        elements.append(Paragraph("Charges", heading_style))

        charges_data = [
            ['Base Entry Fee:', f"₹{transaction.base_charge:.2f}"],
            ['Parking Charges:', f"₹{transaction.hourly_charge:.2f}"],
            ['', ''],
            ['Total Amount:', f"₹{transaction.total_amount:.2f}"],
        ]

        charges_table = Table(charges_data, colWidths=[2.5 * inch, 3.5 * inch])
        charges_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LINEABOVE', (0, -1), (-1, -1), 2, colors.black),
            ('LINEBELOW', (0, -1), (-1, -1), 2, colors.black),
            ('FONTSIZE', (0, -1), (-1, -1), 14),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1a237e')),
        ]))
        elements.append(charges_table)
        elements.append(Spacer(1, 0.3 * inch))

        # Grace period note
        if transaction.grace_period_applied:
            grace_note = Paragraph(
                f"<i>Grace period of {Config.GRACE_PERIOD_MINUTES} minutes applied - No charges</i>",
                normal_style
            )
            elements.append(grace_note)
            elements.append(Spacer(1, 0.2 * inch))

        # Payment Status
        payment_status = f"Payment Status: {transaction.payment_status.upper()}"
        if transaction.payment_method:
            payment_status += f" ({transaction.payment_method.upper()})"

        payment_para = Paragraph(payment_status, normal_style)
        elements.append(payment_para)
        elements.append(Spacer(1, 0.4 * inch))

        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
            alignment=TA_CENTER
        )

        footer_text = "Thank you for using Smart Parking System!<br/>For support, contact: support@smartparking.com | +91-1234567890"
        footer = Paragraph(footer_text, footer_style)
        elements.append(footer)

        # Build PDF
        doc.build(elements)

        return output_path

    @staticmethod
    def get_pricing_info():
        """Get current pricing information"""
        return {
            'base_rate': Config.BASE_RATE,
            'hourly_rate': Config.HOURLY_RATE,
            'daily_rate': Config.DAILY_RATE,
            'max_daily_charge': Config.MAX_DAILY_CHARGE,
            'grace_period_minutes': Config.GRACE_PERIOD_MINUTES,
            'currency': 'INR',
            'currency_symbol': '₹'
        }
