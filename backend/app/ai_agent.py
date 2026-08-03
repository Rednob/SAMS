# app/ai_agent.py

import random
import json
from datetime import datetime
from flask import session, url_for
from app import db
from app.models import (
    User,
    Show,
    Seat,
    Ticket,
    Sale,
    Conversation,
    ChatMessage,
    ShowSalesperson
)


class AIBookingAgent:
    """Intelligent booking assistant with guided selection and interactive seat map"""

    def __init__(self, show_id=None, customer_id=None):
        """Initialize the AI agent"""
        self.show_id = show_id
        self.customer_id = customer_id
        self.agent = None
        self.show = None
        self.salesperson_record = None
        self.conversation = None
        self.context = {
            'step': 'welcome',
            'selected_show_id': None,
            'selected_seats': [],
            'selected_quantity': 0,
            'seat_type': None,
            'total_price': 0,
            'customer_name': None,
            'customer_email': None,
            'customer_phone': None,
            'booking_confirmed': False,
            'seat_selection_mode': False
        }

        if show_id and customer_id:
            self.initialize_agent()

    def initialize_agent(self):
        """Initialize or assign an agent for the show"""
        self.show = Show.query.get(self.show_id)

        if not self.show:
            raise ValueError("Show not found")

        team_members = ShowSalesperson.query.filter_by(
            show_id=self.show_id,
            is_active=True
        ).all()

        if not team_members:
            raise ValueError("No sales team assigned to this show")

        selected_member = self.select_agent_with_load_balancing(team_members)
        self.agent = selected_member.salesperson
        self.salesperson_record = selected_member

        self.start_conversation()

    def select_agent_with_load_balancing(self, team_members):
        """Select agent with fewest tickets sold"""
        min_tickets = min([m.tickets_sold for m in team_members])
        least_busy = [m for m in team_members if m.tickets_sold == min_tickets]

        if len(least_busy) > 1:
            return random.choice(least_busy)
        return least_busy[0]

    def start_conversation(self):
        """Start a new conversation session"""
        session_id = f"session_{int(datetime.utcnow().timestamp())}_{self.customer_id}_{random.randint(1000, 9999)}"

        self.conversation = Conversation(
            customer_id=self.customer_id,
            agent_id=self.agent.id,
            show_id=self.show_id,
            session_id=session_id,
            status='active'
        )
        db.session.add(self.conversation)
        db.session.commit()

        self.context['selected_show_id'] = self.show.id
        self.add_system_message(self.get_welcome_message())

    def get_show(self):
        """Get the show object from the stored ID"""
        show_id = self.context.get('selected_show_id')
        if show_id:
            return Show.query.get(show_id)
        return self.show

    def get_welcome_message(self):
        """Generate welcome message with guided options"""
        agent_name = self.agent.agent_name or self.agent.full_name
        show = self.get_show()

        balcony_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Balcony',
            status='Available',
            is_complimentary=False
        ).count()

        ordinary_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Ordinary',
            status='Available',
            is_complimentary=False
        ).count()

        vip_count = Seat.query.filter_by(
            show_id=show.id,
            is_complimentary=True,
            status='Available'
        ).count()

        welcome = f"👋 Hello! I'm {agent_name}, your booking assistant for {show.show_name}.\n\n"
        welcome += f"📅 {show.show_date} at {show.show_time.strftime('%I:%M %p')}\n\n"
        welcome += f"🎟️ Available seats:\n"
        welcome += f"   🏛️ Balcony: {balcony_available} seats (KES {show.balcony_price} each)\n"
        welcome += f"   💺 Ordinary: {ordinary_available} seats (KES {show.ordinary_price} each)\n"
        welcome += f"   🟡 VIP/Complimentary: {vip_count} seats (Reserved)\n\n"
        welcome += f"Please choose an option below to continue:"

        return welcome

    def get_guided_options(self):
        """Get guided options based on current step"""
        step = self.context.get('step', 'welcome')
        show = self.get_show()

        if step == 'welcome':
            return {
                'type': 'welcome',
                'options': [
                    {'id': 'book', 'label': '🎟️ Book Tickets', 'class': 'option-btn-success'},
                    {'id': 'seat_map', 'label': '🗺️ View Seat Map', 'class': 'option-btn-info'},
                    {'id': 'availability', 'label': '🔍 Check Availability', 'class': 'option-btn-primary'},
                    {'id': 'info', 'label': '📋 Show Info', 'class': 'option-btn-secondary'},
                    {'id': 'cancel', 'label': '❌ Cancel', 'class': 'option-btn-danger'}
                ]
            }

        elif step == 'seat_type':
            if not show:
                return {
                    'type': 'error',
                    'options': [
                        {'id': 'cancel', 'label': '❌ Cancel', 'class': 'option-btn-danger'}
                    ]
                }

            balcony_available = Seat.query.filter_by(
                show_id=show.id,
                seat_type='Balcony',
                status='Available',
                is_complimentary=False
            ).count()

            ordinary_available = Seat.query.filter_by(
                show_id=show.id,
                seat_type='Ordinary',
                status='Available',
                is_complimentary=False
            ).count()

            options = []
            if balcony_available > 0:
                options.append({
                    'id': 'balcony',
                    'label': f'🏛️ Balcony ({balcony_available} available)',
                    'class': 'option-btn-primary'
                })
            if ordinary_available > 0:
                options.append({
                    'id': 'ordinary',
                    'label': f'💺 Ordinary ({ordinary_available} available)',
                    'class': 'option-btn-info'
                })
            options.append({
                'id': 'back',
                'label': '◀️ Back',
                'class': 'option-btn-secondary'
            })

            return {
                'type': 'seat_type',
                'options': options
            }

        elif step == 'seat_selection':
            return {
                'type': 'seat_selection',
                'options': [
                    {'id': 'confirm_seats', 'label': '✅ Confirm Selected Seats', 'class': 'option-btn-success'},
                    {'id': 'back', 'label': '◀️ Back', 'class': 'option-btn-secondary'},
                    {'id': 'cancel', 'label': '❌ Cancel', 'class': 'option-btn-danger'}
                ]
            }

        elif step == 'confirmation':
            total = self.context.get('total_price', 0)
            quantity = len(self.context.get('selected_seats', []))
            seat_type = self.context.get('seat_type', '')

            return {
                'type': 'confirmation',
                'options': [
                    {'id': 'confirm', 'label': '✅ Confirm Booking', 'class': 'option-btn-success'},
                    {'id': 'back', 'label': '◀️ Back to Seats', 'class': 'option-btn-secondary'},
                    {'id': 'cancel', 'label': '❌ Cancel', 'class': 'option-btn-danger'}
                ]
            }

        elif step == 'completed':
            return {
                'type': 'completed',
                'options': [
                    {'id': 'done', 'label': '🏠 Return to Dashboard', 'class': 'option-btn-success'}
                ]
            }

        else:
            return {
                'type': 'default',
                'options': [
                    {'id': 'book', 'label': '🎟️ Book Tickets', 'class': 'option-btn-success'},
                    {'id': 'cancel', 'label': '❌ Cancel', 'class': 'option-btn-danger'}
                ]
            }

    def process_action(self, action, data=None):
        """Process a guided action from the user"""
        self.context['step'] = 'processing'

        if action == 'book':
            return self.handle_book()
        elif action == 'seat_map':
            return self.show_seat_map()
        elif action == 'availability':
            return self.check_availability()
        elif action == 'info':
            return self.handle_show_info()
        elif action == 'cancel':
            return self.cancel_conversation()
        elif action in ['balcony', 'ordinary']:
            self.context['seat_type'] = action
            self.context['selected_seats'] = []
            self.context['total_price'] = 0
            self.context['step'] = 'seat_selection'
            return self.show_seat_map()
        elif action == 'select_seat':
            if data and 'seat_id' in data:
                return self.toggle_seat_selection(data['seat_id'])
            else:
                return {
                    'intent': 'error',
                    'message': "❌ No seat specified. Please try again.",
                    'options': self.get_guided_options()
                }
        elif action == 'confirm_seats':
            return self.confirm_seat_selection()
        elif action == 'confirm':
            return self.confirm_booking()
        elif action == 'back':
            return self.go_back()
        elif action == 'done':
            return self.go_to_dashboard()
        else:
            return {
                'intent': 'error',
                'message': "I didn't understand that. Please use the buttons below.",
                'options': self.get_guided_options()
            }

    def show_seat_map(self):
        """Generate and display the seat map with interactive grid"""
        show = self.get_show()
        seat_type = self.context.get('seat_type')

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        if seat_type:
            seats = Seat.query.filter_by(
                show_id=show.id,
                seat_type=seat_type.title()
            ).order_by(Seat.seat_number).all()
        else:
            seats = Seat.query.filter_by(
                show_id=show.id
            ).order_by(Seat.seat_number).all()

        seat_map = []
        selected_seats = self.context.get('selected_seats', [])

        for seat in seats:
            status = 'available'
            if seat.status == 'Booked':
                status = 'booked'
            elif seat.is_complimentary:
                status = 'vip'
            seat_map.append({
                'id': seat.id,
                'number': seat.seat_number,
                'type': seat.seat_type,
                'status': status,
                'selected': seat.id in selected_seats
            })

        selected_count = len(selected_seats)
        max_seats = 10

        message = f"🗺️ **Seat Map for {show.show_name}**\n\n"
        message += f"📌 **Legend:**\n"
        message += f"   🟢 Green = Available\n"
        message += f"   🟡 Yellow = VIP (Complimentary)\n"
        message += f"   🔴 Red = Booked\n"
        message += f"   ✅ Checked = Your Selection\n\n"

        if seat_type:
            message += f"🎯 **{seat_type.title()} Seats:**\n"
        else:
            message += f"🎯 **All Seats:**\n"

        for i in range(0, len(seat_map), 10):
            row = seat_map[i:i+10]
            row_display = "   "
            for s in row:
                if s['selected']:
                    row_display += "✅ "
                elif s['status'] == 'booked':
                    row_display += "🔴 "
                elif s['status'] == 'vip':
                    row_display += "🟡 "
                else:
                    row_display += "🟢 "
            message += row_display + "\n"

        message += f"\n📊 Selected: {selected_count} seats"
        if selected_count > 0:
            message += f"\n💰 Total: KES {self.context.get('total_price', 0)}"

        message += f"\n\n💡 Click on seats below to select/deselect them (max {max_seats})"

        self.context['seat_map'] = seat_map
        self.context['step'] = 'seat_selection'

        return {
            'intent': 'seat_selection',
            'message': message,
            'options': self.get_guided_options(),
            'seat_map': seat_map,
            'selected_count': selected_count,
            'max_seats': max_seats,
            'selected_seats': selected_seats
        }

    def toggle_seat_selection(self, seat_id):
        """Toggle seat selection"""
        show = self.get_show()
        seat = Seat.query.get(seat_id)

        if not seat or seat.show_id != show.id:
            return {
                'intent': 'error',
                'message': "❌ Invalid seat selected.",
                'options': self.get_guided_options()
            }

        if seat.status == 'Booked':
            return {
                'intent': 'error',
                'message': f"❌ Seat {seat.seat_number} is already booked.",
                'options': self.get_guided_options()
            }

        if seat.is_complimentary:
            return {
                'intent': 'error',
                'message': f"🟡 Seat {seat.seat_number} is a VIP seat and cannot be booked online.",
                'options': self.get_guided_options()
            }

        selected_seats = self.context.get('selected_seats', [])
        max_seats = 10

        print(f"🔄 Current selected seats before toggle: {selected_seats}")
        print(f"🔄 Toggling seat: {seat_id}")

        if seat_id in selected_seats:
            selected_seats.remove(seat_id)
            self.context['selected_seats'] = selected_seats
            selection_message = f"✅ Seat {seat.seat_number} deselected."
        else:
            if len(selected_seats) >= max_seats:
                return {
                    'intent': 'error',
                    'message': f"❌ You can only select up to {max_seats} seats. Deselect some first.",
                    'options': self.get_guided_options()
                }
            selected_seats.append(seat_id)
            self.context['selected_seats'] = selected_seats
            selection_message = f"✅ Seat {seat.seat_number} selected!"

        print(f"📊 Selected seats after toggle: {self.context['selected_seats']}")

        if selected_seats:
            seat_type = self.context.get('seat_type', 'ordinary')
            price = show.balcony_price if seat_type == 'balcony' else show.ordinary_price
            self.context['total_price'] = len(selected_seats) * float(price)
        else:
            self.context['total_price'] = 0

        print(f"💰 Total price: {self.context['total_price']}")

        result = self.show_seat_map()
        result['message'] = selection_message + "\n\n" + result['message']
        result['selected_count'] = len(selected_seats)
        result['selected_seats'] = selected_seats

        return result

    def confirm_seat_selection(self):
        """Confirm selected seats and proceed to booking confirmation"""
        selected_seats = self.context.get('selected_seats', [])
        show = self.get_show()

        print(f"🔍 CONFIRMING - Selected seats: {selected_seats}")

        if not selected_seats:
            return {
                'intent': 'error',
                'message': "❌ Please select at least one seat before confirming.",
                'options': self.get_guided_options()
            }

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        seat_type = self.context.get('seat_type', 'ordinary')
        price = show.balcony_price if seat_type == 'balcony' else show.ordinary_price
        total = len(selected_seats) * float(price)

        self.context['step'] = 'confirmation'
        self.context['total_price'] = total
        self.context['selected_quantity'] = len(selected_seats)

        seat_numbers = []
        for seat_id in selected_seats:
            seat = Seat.query.get(seat_id)
            if seat:
                seat_numbers.append(seat.seat_number)

        print(f"📊 Seat numbers: {seat_numbers}")

        message = f"🛒 **Booking Summary**\n\n"
        message += f"🎭 Show: {show.show_name}\n"
        message += f"💺 Seats: {', '.join(seat_numbers)}\n"
        message += f"🏷️ Type: {seat_type.title()}\n"
        message += f"🧮 Quantity: {len(selected_seats)}\n"
        message += f"💰 Price per seat: KES {price}\n"
        message += f"📊 Subtotal: {len(selected_seats)} × KES {price} = KES {total}\n\n"
        message += f"🛒 **Total: KES {total}**\n\n"
        message += f"Shall I confirm your booking?"

        return {
            'intent': 'confirmation',
            'message': message,
            'options': self.get_guided_options()
        }

    def handle_book(self):
        """Start the booking process"""
        show = self.get_show()

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        balcony_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Balcony',
            status='Available',
            is_complimentary=False
        ).count()

        ordinary_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Ordinary',
            status='Available',
            is_complimentary=False
        ).count()

        if balcony_available == 0 and ordinary_available == 0:
            return {
                'intent': 'fully_booked',
                'message': f"😅 I'm sorry, {show.show_name} is completely sold out! Please check other shows.",
                'options': {'type': 'default', 'options': []}
            }

        self.context['step'] = 'seat_type'
        self.context['selected_seats'] = []
        self.context['total_price'] = 0

        message = f"🎟️ Great! Let's find you tickets for {show.show_name}.\n\n"
        message += f"📊 **Available Seats:**\n"
        if balcony_available > 0:
            message += f"   🏛️ Balcony: {balcony_available} seats (KES {show.balcony_price} each)\n"
        if ordinary_available > 0:
            message += f"   💺 Ordinary: {ordinary_available} seats (KES {show.ordinary_price} each)\n"
        message += f"\nWhich seat type would you like to view?"

        return {
            'intent': 'seat_type',
            'message': message,
            'options': self.get_guided_options()
        }

    def confirm_booking(self):
        """Confirm and complete booking with QR code generation"""
        customer = User.query.get(self.customer_id)

        if not customer:
            return {
                'intent': 'error',
                'message': "❌ I couldn't find your account. Please try logging in again.",
                'options': {'type': 'default', 'options': []}
            }

        show = self.get_show()
        selected_seats = self.context.get('selected_seats', [])

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        if not selected_seats:
            return {
                'intent': 'error',
                'message': "❌ No seats selected. Please go back and select seats.",
                'options': self.get_guided_options()
            }

        seat_type = self.context.get('seat_type', 'ordinary')
        price = show.balcony_price if seat_type == 'balcony' else show.ordinary_price

        seats = Seat.query.filter(Seat.id.in_(selected_seats)).all()

        for seat in seats:
            if seat.status != 'Available':
                return {
                    'intent': 'error',
                    'message': f"😅 Seat {seat.seat_number} is no longer available. Please refresh and select again.",
                    'options': self.get_guided_options()
                }

        try:
            from app.utils.qr_helper import generate_qr_code
        except ImportError:
            def generate_qr_code(ticket):
                return None

        ticket_numbers = []
        total_price = 0
        created_tickets = []

        for seat in seats:
            ticket_number = f"SAMS-{datetime.utcnow().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

            ticket = Ticket(
                ticket_number=ticket_number,
                show_id=show.id,
                seat_id=seat.id,
                customer_name=customer.full_name,
                customer_email=customer.email,
                customer_phone=customer.phone,
                ticket_price=price,
                status='Booked',
                booked_by=self.agent.id,
                booking_type='ai_guided',
                conversation_id=self.conversation.id
            )
            db.session.add(ticket)
            db.session.flush()

            try:
                qr_code = generate_qr_code(ticket)
                ticket.qr_code = qr_code
            except:
                pass

            ticket_numbers.append(ticket_number)
            total_price += float(price)
            created_tickets.append(ticket)

            seat.status = 'Booked'

            commission = float(price) * (float(self.agent.commission_rate) / 100)
            sale = Sale(
                ticket_id=ticket.id,
                salesperson_id=self.agent.id,
                commission=commission,
                booking_method='ai_guided'
            )
            db.session.add(sale)

        self.salesperson_record.tickets_sold += len(seats)
        self.salesperson_record.total_revenue += total_price
        self.salesperson_record.commission_earned += commission * len(seats)

        self.conversation.status = 'completed'
        self.conversation.end_time = datetime.utcnow()

        db.session.commit()

        self.context['step'] = 'completed'
        self.context['booking_confirmed'] = True

        seat_numbers = [s.seat_number for s in seats]

        message = f"🎉 **BOOKING CONFIRMED!**\n\n"
        message += f"📱 Ticket numbers:\n"
        for tn in ticket_numbers:
            message += f"  • {tn}\n"
        message += f"\n🏛️ Show: {show.show_name}\n"
        message += f"💺 Seats: {', '.join(seat_numbers)}\n"
        message += f"💰 Total: KES {total_price}\n\n"
        message += f"📧 A confirmation email has been sent to {customer.email}\n\n"
        message += f"Thank you for booking with {self.agent.agent_name or self.agent.full_name}! 🎭\n\n"
        message += f"🎫 Your ticket includes a QR code for easy verification at the entrance.\n\n"
        message += f"Click 'Return to Dashboard' to view your tickets and print receipts."

        return {
            'intent': 'booking_completed',
            'message': message,
            'options': self.get_guided_options(),
            'booking_data': {
                'ticket_numbers': ticket_numbers,
                'tickets': created_tickets,
                'show': show.show_name,
                'seats': seat_numbers,
                'quantity': len(seats),
                'total': total_price,
                'agent': self.agent.full_name
            }
        }

    def check_availability(self):
        """Check seat availability"""
        show = self.get_show()

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        balcony_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Balcony',
            status='Available',
            is_complimentary=False
        ).count()

        ordinary_available = Seat.query.filter_by(
            show_id=show.id,
            seat_type='Ordinary',
            status='Available',
            is_complimentary=False
        ).count()

        vip_available = Seat.query.filter_by(
            show_id=show.id,
            is_complimentary=True,
            status='Available'
        ).count()

        total_available = balcony_available + ordinary_available

        message = f"🎫 **Seat availability for {show.show_name}:**\n\n"
        message += f"🏛️ Balcony: {balcony_available} seats available (KES {show.balcony_price} each)\n"
        message += f"💺 Ordinary: {ordinary_available} seats available (KES {show.ordinary_price} each)\n"
        message += f"🟡 VIP/Complimentary: {vip_available} seats (Reserved)\n"
        message += f"📊 Total bookable: {total_available} seats\n\n"

        if total_available > 0:
            message += f"Would you like to book tickets? Click 'Book Tickets' below."
        else:
            message += f"😅 This show is fully booked! Check out other shows."

        return {
            'intent': 'availability',
            'message': message,
            'options': self.get_guided_options()
        }

    def handle_show_info(self):
        """Show information about the show"""
        show = self.get_show()

        if not show:
            return {
                'intent': 'error',
                'message': "❌ Show not found. Please try again.",
                'options': self.get_guided_options()
            }

        total_seats = Seat.query.filter_by(show_id=show.id).count()
        available_seats = Seat.query.filter_by(show_id=show.id, status='Available', is_complimentary=False).count()
        vip_count = Seat.query.filter_by(show_id=show.id, is_complimentary=True).count()

        message = f"📋 **{show.show_name}**\n\n"
        message += f"📅 Date: {show.show_date}\n"
        message += f"⏰ Time: {show.show_time.strftime('%I:%M %p')}\n"
        message += f"🏛️ Balcony: KES {show.balcony_price} ({show.balcony_seats} total)\n"
        message += f"💺 Ordinary: KES {show.ordinary_price} ({show.ordinary_seats} total)\n"
        message += f"🟡 VIP/VVIP: {vip_count} seats (Complimentary)\n"
        message += f"🎟️ Available seats: {available_seats} out of {total_seats}\n"
        message += f"👥 Team: {len(show.sales_team)} agents available\n\n"
        message += f"Would you like to book tickets? Click 'Book Tickets' below."

        return {
            'intent': 'show_info',
            'message': message,
            'options': self.get_guided_options()
        }

    def go_back(self):
        """Go back to previous step"""
        current_step = self.context.get('step', 'welcome')

        if current_step == 'seat_type':
            self.context['step'] = 'welcome'
            self.context['selected_seats'] = []
            return {
                'intent': 'back',
                'message': "◀️ Back to main menu. What would you like to do?",
                'options': self.get_guided_options()
            }
        elif current_step == 'seat_selection':
            self.context['step'] = 'seat_type'
            self.context['selected_seats'] = []
            return {
                'intent': 'back',
                'message': "◀️ Back to seat type selection. Which seat type would you prefer?",
                'options': self.get_guided_options()
            }
        elif current_step == 'confirmation':
            self.context['step'] = 'seat_selection'
            return {
                'intent': 'back',
                'message': "◀️ Back to seat selection. Click on seats to select/deselect them.",
                'options': self.get_guided_options()
            }
        else:
            return {
                'intent': 'back',
                'message': "You're already at the main menu. What would you like to do?",
                'options': self.get_guided_options()
            }

    def go_to_dashboard(self):
        """Return to dashboard"""
        return {
            'intent': 'dashboard',
            'message': "🏠 Returning to dashboard. You can view your tickets in 'My Tickets'.",
            'options': {'type': 'redirect', 'options': []},
            'redirect': '/customer/dashboard'
        }

    def cancel_conversation(self):
        """Cancel conversation"""
        if self.conversation:
            self.conversation.status = 'abandoned'
            self.conversation.end_time = datetime.utcnow()
            db.session.commit()

        return {
            'intent': 'cancel',
            'message': f"👋 Booking cancelled. {self.agent.agent_name or self.agent.full_name} is here anytime you need help. 🎭",
            'options': {'type': 'canceled', 'options': []}
        }

    def get_agent_info(self):
        """Get agent information"""
        return {
            'id': self.agent.id,
            'name': self.agent.agent_name or self.agent.full_name,
            'avatar': self.agent.agent_avatar,
            'personality': self.agent.agent_personality or 'friendly',
            'bio': self.agent.agent_bio,
            'commission_rate': self.agent.commission_rate,
            'show_name': self.show.show_name if self.show else None
        }

    def add_system_message(self, message):
        """Add system message to conversation"""
        msg = ChatMessage(
            conversation_id=self.conversation.id,
            sender_type='system',
            sender_id=None,
            message=message,
            intent='system'
        )
        db.session.add(msg)
        db.session.commit()
        return msg

    def add_agent_message(self, message, intent=None):
        """Add agent message to conversation"""
        msg = ChatMessage(
            conversation_id=self.conversation.id,
            sender_type='agent',
            sender_id=self.agent.id,
            message=message,
            intent=intent
        )
        db.session.add(msg)
        db.session.commit()
        return msg

    def add_customer_message(self, message):
        """Add customer message to conversation"""
        msg = ChatMessage(
            conversation_id=self.conversation.id,
            sender_type='customer',
            sender_id=self.customer_id,
            message=message,
            intent=None
        )
        db.session.add(msg)
        db.session.commit()
        return msg