# app/utils/qr_helper.py

import qrcode
import base64
from io import BytesIO
from datetime import datetime
from flask import url_for


def generate_qr_code(ticket):
    """
    Generate a QR code for a ticket
    
    Args:
        ticket: Ticket object
    
    Returns:
        str: Base64 encoded QR code image
    """
    # Create QR code data
    qr_data = {
        'ticket_number': ticket.ticket_number,
        'show': ticket.show.show_name,
        'date': ticket.show.show_date.strftime('%Y-%m-%d'),
        'time': ticket.show.show_time.strftime('%H:%M'),
        'seat': ticket.seat.seat_number,
        'customer': ticket.customer_name,
        'price': str(ticket.ticket_price)
    }
    
    # Convert to string
    qr_text = f"""
    🎭 SAMS TICKET
    Ticket: {ticket.ticket_number}
    Show: {ticket.show.show_name}
    Date: {ticket.show.show_date}
    Time: {ticket.show.show_time.strftime('%I:%M %p')}
    Seat: {ticket.seat.seat_number}
    Customer: {ticket.customer_name}
    """
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_text)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"


def generate_ticket_qr(ticket_id):
    """
    Generate QR code for a specific ticket
    
    Args:
        ticket_id: Ticket ID
    
    Returns:
        str: Base64 encoded QR code image
    """
    from app.models import Ticket
    ticket = Ticket.query.get(ticket_id)
    if ticket:
        return generate_qr_code(ticket)
    return None