from app import db
from datetime import datetime


# =========================
# USERS
# =========================

class User(db.Model):

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    full_name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(50),
        nullable=False
    )

    # ========== PHONE FIELD ==========
    phone = db.Column(
        db.String(20),
        nullable=True
    )
    # ========== END PHONE FIELD ==========

    # ========== AI AGENT FIELDS ==========
    agent_name = db.Column(
        db.String(100),
        nullable=True
    )
    
    agent_avatar = db.Column(
        db.String(255),
        nullable=True
    )
    
    agent_greeting = db.Column(
        db.Text,
        nullable=True
    )
    
    agent_personality = db.Column(
        db.String(50),
        default='friendly'
    )
    
    agent_bio = db.Column(
        db.Text,
        nullable=True
    )
    
    commission_rate = db.Column(
        db.Numeric(5,2),
        default=5.00
    )
    
    is_active = db.Column(
        db.Boolean,
        default=True
    )
    # ========== END AI AGENT FIELDS ==========

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # ========== EXISTING RELATIONSHIPS ==========
    sales = db.relationship(
        "Sale",
        back_populates="salesperson",
        cascade="all, delete-orphan"
    )
    
    # ========== NEW RELATIONSHIPS ==========
    assigned_shows = db.relationship(
        "ShowSalesperson",
        back_populates="salesperson",
        cascade="all, delete-orphan"
    )
    
    conversations = db.relationship(
        "Conversation",
        back_populates="agent",
        foreign_keys="Conversation.agent_id"
    )
    
    customer_conversations = db.relationship(
        "Conversation",
        back_populates="customer",
        foreign_keys="Conversation.customer_id"
    )
    
    bookings = db.relationship(
        "Ticket",
        back_populates="booked_by_user",
        foreign_keys="Ticket.booked_by"
    )
    # ========== END NEW RELATIONSHIPS ==========


# =========================
# SHOWS
# =========================

class Show(db.Model):

    __tablename__ = "shows"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    show_name = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    # SHOW POSTER IMAGE
    image = db.Column(
        db.String(255),
        nullable=True
    )

    show_date = db.Column(
        db.Date,
        nullable=False
    )

    show_time = db.Column(
        db.Time,
        nullable=False
    )

    balcony_price = db.Column(
        db.Numeric(10,2),
        nullable=False
    )

    ordinary_price = db.Column(
        db.Numeric(10,2),
        nullable=False
    )

    balcony_seats = db.Column(
        db.Integer,
        nullable=False
    )

    ordinary_seats = db.Column(
        db.Integer,
        nullable=False
    )

    complimentary_seats = db.Column(
        db.Integer,
        default=0
    )

    status = db.Column(
        db.String(30),
        default="Active"
    )

    # ========== EXISTING RELATIONSHIPS ==========
    seats = db.relationship(
        "Seat",
        back_populates="show",
        cascade="all, delete-orphan"
    )

    tickets = db.relationship(
        "Ticket",
        back_populates="show",
        cascade="all, delete-orphan"
    )

    expenses = db.relationship(
        "Expense",
        back_populates="show",
        cascade="all, delete-orphan"
    )
    
    # ========== NEW RELATIONSHIP ==========
    sales_team = db.relationship(
        "ShowSalesperson",
        back_populates="show",
        cascade="all, delete-orphan"
    )
    
    conversations = db.relationship(
        "Conversation",
        back_populates="show"
    )
    # ========== END NEW RELATIONSHIP ==========


# =========================
# SHOW SALESPERSON
# =========================

class ShowSalesperson(db.Model):
    """Links salespersons to specific shows with performance tracking"""
    
    __tablename__ = "show_salespersons"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    show_id = db.Column(
        db.Integer,
        db.ForeignKey("shows.id"),
        nullable=False
    )

    salesperson_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    assigned_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )

    # Performance tracking
    tickets_sold = db.Column(
        db.Integer,
        default=0
    )

    total_revenue = db.Column(
        db.Numeric(10,2),
        default=0
    )

    commission_earned = db.Column(
        db.Numeric(10,2),
        default=0
    )

    # Relationships
    show = db.relationship(
        "Show",
        back_populates="sales_team"
    )

    salesperson = db.relationship(
        "User",
        back_populates="assigned_shows"
    )


# =========================
# CONVERSATION
# =========================

class Conversation(db.Model):
    """Tracks AI chat conversations between customers and agents"""
    
    __tablename__ = "conversations"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    agent_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    show_id = db.Column(
        db.Integer,
        db.ForeignKey("shows.id"),
        nullable=True
    )

    session_id = db.Column(
        db.String(100),
        nullable=False
    )

    start_time = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    end_time = db.Column(
        db.DateTime,
        nullable=True
    )

    status = db.Column(
        db.String(30),
        default='active'
    )

    # ========== CONTEXT FIELD ==========
    context = db.Column(
        db.JSON,
        default=dict,
        nullable=False
    )
    # ========== END CONTEXT FIELD ==========

    # Relationships
    customer = db.relationship(
        "User",
        foreign_keys=[customer_id],
        back_populates="customer_conversations"
    )

    agent = db.relationship(
        "User",
        foreign_keys=[agent_id],
        back_populates="conversations"
    )

    show = db.relationship(
        "Show",
        back_populates="conversations"
    )

    messages = db.relationship(
        "ChatMessage",
        back_populates="conversation",
        cascade="all, delete-orphan"
    )


# =========================
# CHAT MESSAGE
# =========================

class ChatMessage(db.Model):
    """Individual messages within a conversation"""
    
    __tablename__ = "chat_messages"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey("conversations.id"),
        nullable=False
    )

    sender_type = db.Column(
        db.String(20),
        nullable=False
    )
    # Values: 'customer', 'agent', 'system'

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    intent = db.Column(
        db.String(50),
        nullable=True
    )

    context = db.Column(
        db.JSON,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # Relationships
    conversation = db.relationship(
        "Conversation",
        back_populates="messages"
    )

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id]
    )


# =========================
# SEATS
# =========================

class Seat(db.Model):

    __tablename__ = "seats"

    __table_args__ = (
        db.UniqueConstraint(
            "show_id",
            "seat_number",
            name="unique_show_seat"
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    show_id = db.Column(
        db.Integer,
        db.ForeignKey("shows.id"),
        nullable=False
    )

    seat_number = db.Column(
        db.String(20),
        nullable=False
    )

    seat_type = db.Column(
        db.String(50),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="Available"
    )

    is_complimentary = db.Column(
        db.Boolean,
        default=False
    )

    show = db.relationship(
        "Show",
        back_populates="seats"
    )

    ticket = db.relationship(
        "Ticket",
        back_populates="seat",
        uselist=False
    )


# =========================
# TICKETS
# =========================

class Ticket(db.Model):

    __tablename__ = "tickets"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    ticket_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    show_id = db.Column(
        db.Integer,
        db.ForeignKey("shows.id"),
        nullable=False
    )

    seat_id = db.Column(
        db.Integer,
        db.ForeignKey("seats.id"),
        nullable=False
    )

    customer_name = db.Column(
        db.String(100),
        nullable=False
    )

    customer_email = db.Column(
        db.String(120),
        nullable=True
    )

    customer_phone = db.Column(
        db.String(20),
        nullable=True
    )

    ticket_price = db.Column(
        db.Numeric(10,2),
        nullable=False
    )

    booking_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    status = db.Column(
        db.String(50),
        default="Booked"
    )

    refund_amount = db.Column(
        db.Numeric(10,2),
        default=0
    )

    cancelled_date = db.Column(
        db.DateTime,
        nullable=True
    )

    # ========== QR CODE FIELD ==========
    qr_code = db.Column(
        db.Text,
        nullable=True
    )
    # ========== END QR CODE FIELD ==========

    # ========== NEW FIELDS ==========
    booked_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )
    
    booking_type = db.Column(
        db.String(20),
        default='ai_guided'
    )
    # Values: 'ai_guided', 'self', 'inperson'
    
    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey("conversations.id"),
        nullable=True
    )
    # ========== END NEW FIELDS ==========

    # ========== EXISTING RELATIONSHIPS ==========
    show = db.relationship(
        "Show",
        back_populates="tickets"
    )

    seat = db.relationship(
        "Seat",
        back_populates="ticket"
    )

    sale = db.relationship(
        "Sale",
        back_populates="ticket",
        uselist=False
    )
    
    # ========== NEW RELATIONSHIPS ==========
    booked_by_user = db.relationship(
        "User",
        foreign_keys=[booked_by],
        back_populates="bookings"
    )
    
    conversation = db.relationship(
        "Conversation",
        foreign_keys=[conversation_id]
    )
    # ========== END NEW RELATIONSHIPS ==========


# =========================
# SALES
# =========================

class Sale(db.Model):

    __tablename__ = "sales"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id"),
        nullable=False
    )

    salesperson_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    commission = db.Column(
        db.Numeric(10,2),
        default=0
    )

    sale_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # ========== NEW FIELD ==========
    booking_method = db.Column(
        db.String(20),
        default='ai_guided'
    )
    # ========== END NEW FIELD ==========

    # Relationships
    ticket = db.relationship(
        "Ticket",
        back_populates="sale"
    )

    salesperson = db.relationship(
        "User",
        back_populates="sales"
    )


# =========================
# EXPENSES
# =========================

class Expense(db.Model):

    __tablename__ = "expenses"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    show_id = db.Column(
        db.Integer,
        db.ForeignKey("shows.id"),
        nullable=False
    )

    expense_type = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    amount = db.Column(
        db.Numeric(10,2),
        nullable=False
    )

    expense_date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    show = db.relationship(
        "Show",
        back_populates="expenses"
    )