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

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


    sales = db.relationship(
        "Sale",
        back_populates="salesperson",
        cascade="all, delete-orphan"
    )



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


    # NEW: SHOW POSTER IMAGE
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