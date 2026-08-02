from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

import os
from werkzeug.utils import secure_filename

from datetime import datetime, timedelta

from app import db

from app.models import (
    User,
    Show,
    Seat,
    Ticket,
    Sale,
    Expense
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

import random
import string
import uuid


main = Blueprint(
    "main",
    __name__
)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def is_logged_in():
    return "user_id" in session


def is_manager():
    return session.get("role") == "Manager"


def is_salesperson():
    return session.get("role") == "Salesperson"


def is_accounts():
    return session.get("role") == "Accounts Clerk"


def manager_required():
    return session.get("role") == "Manager"


def salesperson_required():
    return session.get("role") == "Salesperson"


def accounts_required():
    return session.get("role") == "Accounts Clerk"


def generate_ticket_number():
    return "SAMS-" + str(uuid.uuid4())[:8].upper()


# =====================================================
# HOME PAGE
# =====================================================

@main.route("/")
def home():
    shows = Show.query.filter_by(status="Active").all()
    return render_template("home.html", shows=shows)


# =====================================================
# REGISTER
# =====================================================

@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered", "danger")
            return redirect(url_for("main.register"))

        user = User(
            full_name=request.form["name"],
            email=email,
            password=generate_password_hash(request.form["password"]),
            role=request.form["role"]
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash("Account created successfully", "success")
            return redirect(url_for("main.login"))
        except Exception:
            db.session.rollback()
            flash("Registration failed", "danger")

    return render_template("register.html")


# =====================================================
# LOGIN
# =====================================================

@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"]).first()

        if user and check_password_hash(user.password, request.form["password"]):
            session["user_id"] = user.id
            session["name"] = user.full_name
            session["role"] = user.role

            flash("Login successful", "success")

            if user.role == "Manager":
                return redirect(url_for("main.manager"))
            elif user.role == "Salesperson":
                return redirect(url_for("main.salesperson"))
            elif user.role == "Accounts Clerk":
                return redirect(url_for("main.accounts_dashboard"))

        flash("Invalid email or password", "danger")

    return render_template("login.html")


# =====================================================
# MANAGER DASHBOARD
# =====================================================

@main.route("/manager")
def manager():
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))

    shows = Show.query.all()
    total_shows = Show.query.count()
    total_tickets = Ticket.query.count()

    total_revenue = db.session.query(
        db.func.sum(Ticket.ticket_price)
    ).scalar() or 0

    total_seats = Seat.query.count()
    booked_seats = Seat.query.filter_by(status="Booked").count()
    available_seats = total_seats - booked_seats

    if total_seats > 0:
        occupancy = round((booked_seats / total_seats) * 100, 2)
    else:
        occupancy = 0

    show_data = []
    for show in shows:
        tickets = Ticket.query.filter_by(show_id=show.id).count()
        revenue = db.session.query(
            db.func.sum(Ticket.ticket_price)
        ).filter(Ticket.show_id == show.id).scalar() or 0

        show_data.append({
            "show": show,
            "tickets": tickets,
            "revenue": revenue
        })

    return render_template(
        "manager.html",
        name=session["name"],
        total_shows=total_shows,
        total_tickets=total_tickets,
        total_revenue=total_revenue,
        available_seats=available_seats,
        booked_seats=booked_seats,
        occupancy=occupancy,
        show_data=show_data
    )


# =====================================================
# CREATE SHOW
# =====================================================

@main.route("/create_show", methods=["GET", "POST"])
def create_show():
    if session.get("role") != "Manager":
        return redirect("/login")

    if request.method == "POST":

        # Handle image upload
        image_name = None
        image_file = request.files.get("image")

        if image_file and image_file.filename:
            image_name = secure_filename(image_file.filename)
            upload_folder = os.path.join("app", "static", "images")
            os.makedirs(upload_folder, exist_ok=True)
            image_file.save(os.path.join(upload_folder, image_name))

        balcony_total = int(request.form["balcony_seats"])
        ordinary_total = int(request.form["ordinary_seats"])
        vip_balcony = int(request.form.get("vip_balcony", 0))
        vip_ordinary = int(request.form.get("vip_ordinary", 0))

        show = Show(
            show_name=request.form["show_name"],
            description=request.form["description"],
            image=image_name,
            show_date=request.form["show_date"],
            show_time=request.form["show_time"],
            balcony_price=request.form["balcony_price"],
            ordinary_price=request.form["ordinary_price"],
            balcony_seats=balcony_total,
            ordinary_seats=ordinary_total,
            complimentary_seats=vip_balcony + vip_ordinary,
            status="Active"
        )

        db.session.add(show)
        db.session.commit()

        # Create Balcony seats
        for i in range(1, balcony_total + 1):
            is_vip = i <= vip_balcony
            seat = Seat(
                show_id=show.id,
                seat_number=f"B{i}",
                seat_type="Balcony",
                status="Available",
                is_complimentary=is_vip
            )
            db.session.add(seat)

        # Create Ordinary seats
        for i in range(1, ordinary_total + 1):
            is_vip = i <= vip_ordinary
            seat = Seat(
                show_id=show.id,
                seat_number=f"O{i}",
                seat_type="Ordinary",
                status="Available",
                is_complimentary=is_vip
            )
            db.session.add(seat)

        db.session.commit()

        flash("Show created successfully!", "success")
        return redirect("/manager")

    return render_template("create_show.html")


# =====================================================
# EDIT SHOW
# =====================================================

@main.route("/edit_show/<int:id>", methods=["GET", "POST"])
def edit_show(id):
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))

    show = Show.query.get_or_404(id)

    if request.method == "POST":
        try:
            show.show_name = request.form["show_name"]
            show.description = request.form.get("description", "")
            show.show_date = request.form["show_date"]
            show.show_time = request.form["show_time"]
            show.balcony_price = request.form["balcony_price"]
            show.ordinary_price = request.form["ordinary_price"]
            show.status = request.form.get("status", "Active")

            db.session.commit()
            flash("Show updated successfully", "success")
            return redirect(url_for("main.manager"))
        except Exception:
            db.session.rollback()
            flash("Update failed", "danger")

    return render_template("edit_show.html", show=show)


# =====================================================
# DELETE SHOW
# =====================================================

@main.route("/delete_show/<int:id>", methods=["POST"])
def delete_show(id):
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))

    show = Show.query.get_or_404(id)

    try:
        tickets = Ticket.query.filter_by(show_id=id).all()

        for ticket in tickets:
            Sale.query.filter_by(ticket_id=ticket.id).delete()

        Ticket.query.filter_by(show_id=id).delete()
        Seat.query.filter_by(show_id=id).delete()
        Expense.query.filter_by(show_id=id).delete()

        db.session.delete(show)
        db.session.commit()

        flash("Show deleted successfully", "success")
    except Exception:
        db.session.rollback()
        flash("Could not delete show", "danger")

    return redirect(url_for("main.manager"))


# =====================================================
# SALESPERSON DASHBOARD
# =====================================================

@main.route("/salesperson")
def salesperson():
    if not is_salesperson():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))

    shows = Show.query.filter_by(status="Active").all()

    return render_template(
        "salesperson.html",
        name=session["name"],
        shows=shows
    )


# =====================================================
# SEAT SELECTION
# =====================================================

@main.route("/book/<int:show_id>")
def book(show_id):
    if not is_salesperson():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))

    show = Show.query.get_or_404(show_id)
    seats = Seat.query.filter_by(show_id=show_id).all()

    return render_template(
        "booking.html",
        show=show,
        seats=seats
    )


# =====================================================
# CREATE TICKET
# =====================================================

@main.route("/ticket/<int:seat_id>", methods=["GET", "POST"])
def create_ticket(seat_id):
    if not salesperson_required():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))

    seat = Seat.query.get_or_404(seat_id)
    show = Show.query.get_or_404(seat.show_id)

    if seat.is_complimentary:
        flash("This seat is reserved for VIP/official use", "warning")
        return redirect(url_for("main.book", show_id=show.id))

    if seat.status == "Booked":
        flash("Seat already booked", "danger")
        return redirect(url_for("main.book", show_id=show.id))

    if request.method == "POST":
        if seat.seat_type == "Balcony":
            price = show.balcony_price
        else:
            price = show.ordinary_price

        ticket_number = "SAMS-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

        ticket = Ticket(
            ticket_number=ticket_number,
            show_id=show.id,
            seat_id=seat.id,
            customer_name=request.form["customer_name"],
            customer_email=request.form.get("customer_email"),
            customer_phone=request.form.get("customer_phone"),
            ticket_price=price,
            status="Booked"
        )

        db.session.add(ticket)
        db.session.commit()

        seat.status = "Booked"
        db.session.commit()

        sale = Sale(
            ticket_id=ticket.id,
            salesperson_id=session["user_id"],
            commission=float(price) * 0.05
        )

        db.session.add(sale)
        db.session.commit()

        flash("Ticket sold successfully", "success")

        return render_template(
            "receipt.html",
            ticket=ticket,
            show=show,
            seat=seat
        )

    return render_template(
        "ticket.html",
        show=show,
        seat=seat
    )


# =====================================================
# SOLD TICKETS
# =====================================================

@main.route("/tickets")
def sold_tickets():
    if not salesperson_required():
        return redirect(url_for("main.login"))

    tickets = Ticket.query.order_by(Ticket.booking_date.desc()).all()

    return render_template(
        "tickets.html",
        tickets=tickets
    )


# =====================================================
# REPRINT RECEIPT
# =====================================================

@main.route("/receipt/<int:ticket_id>")
def receipt(ticket_id):
    if not salesperson_required():
        return redirect(url_for("main.login"))

    ticket = Ticket.query.get_or_404(ticket_id)
    show = Show.query.get_or_404(ticket.show_id)
    seat = Seat.query.get_or_404(ticket.seat_id)

    return render_template(
        "receipt.html",
        ticket=ticket,
        show=show,
        seat=seat
    )


# =====================================================
# ACCOUNTS DASHBOARD
# =====================================================

@main.route("/accounts")
def accounts_dashboard():
    if not accounts_required():
        flash("Accounts access required", "danger")
        return redirect(url_for("main.login"))

    revenue = db.session.query(db.func.sum(Ticket.ticket_price)).scalar() or 0
    expenses = db.session.query(db.func.sum(Expense.amount)).scalar() or 0
    profit = float(revenue) - float(expenses)

    expense_records = Expense.query.order_by(Expense.expense_date.desc()).all()

    return render_template(
        "accounts.html",
        name=session["name"],
        revenue=revenue,
        expenses=expenses,
        profit=profit,
        expense_records=expense_records
    )


# =====================================================
# ADD EXPENSE
# =====================================================

@main.route("/add_expense", methods=["GET", "POST"])
def add_expense():
    if not accounts_required():
        return redirect(url_for("main.login"))

    if request.method == "POST":
        expense = Expense(
            show_id=request.form["show_id"],
            expense_type=request.form["expense_type"],
            description=request.form.get("description"),
            amount=request.form["amount"]
        )

        db.session.add(expense)
        db.session.commit()

        flash("Expense added successfully", "success")
        return redirect(url_for("main.accounts_dashboard"))

    shows = Show.query.all()

    return render_template(
        "add_expense.html",
        shows=shows
    )


# =====================================================
# CANCEL TICKET
# =====================================================

@main.route("/cancel_ticket/<int:ticket_id>", methods=["POST"])
def cancel_ticket(ticket_id):
    if not salesperson_required():
        return redirect(url_for("main.login"))

    ticket = Ticket.query.get_or_404(ticket_id)

    if ticket.status == "Cancelled":
        flash("Ticket already cancelled", "warning")
        return redirect(url_for("main.sold_tickets"))

    show = ticket.show
    seat = ticket.seat

    show_datetime = datetime.combine(show.show_date, show.show_time)
    current_time = datetime.now()
    days_remaining = (show_datetime - current_time).days

    if days_remaining >= 3:
        deduction = 5
    elif days_remaining >= 1:
        deduction = 15 if seat.seat_type == "Balcony" else 10
    else:
        deduction = float(ticket.ticket_price) * 0.50

    refund = float(ticket.ticket_price) - deduction
    if refund < 0:
        refund = 0

    ticket.status = "Cancelled"
    ticket.refund_amount = refund
    ticket.cancelled_date = datetime.now()
    seat.status = "Available"

    db.session.commit()

    flash(f"Ticket cancelled. Refund KES {refund}", "success")
    return redirect(url_for("main.sold_tickets"))


# =====================================================
# MANAGER REPORTS
# =====================================================

@main.route("/reports")
def reports():
    if not manager_required():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))

    shows = Show.query.all()
    show_reports = []
    total_revenue = 0

    for show in shows:
        tickets_sold = Ticket.query.filter_by(show_id=show.id, status="Booked").count()

        revenue = db.session.query(db.func.sum(Ticket.ticket_price)).filter(
            Ticket.show_id == show.id,
            Ticket.status == "Booked"
        ).scalar() or 0

        total_revenue += float(revenue)

        total_seats = Seat.query.filter_by(show_id=show.id).count()
        booked_seats = Seat.query.filter_by(show_id=show.id, status="Booked").count()

        occupancy = round((booked_seats / total_seats) * 100, 2) if total_seats > 0 else 0

        show_reports.append({
            "show": show,
            "tickets": tickets_sold,
            "revenue": revenue,
            "occupancy": occupancy
        })

    expenses = db.session.query(db.func.sum(Expense.amount)).scalar() or 0
    profit = total_revenue - float(expenses)

    best_show = max(show_reports, key=lambda x: float(x["revenue"])) if show_reports else None

    return render_template(
        "reports.html",
        show_reports=show_reports,
        revenue=total_revenue,
        expenses=expenses,
        profit=profit,
        best_show=best_show
    )


# =====================================================
# SALESPERSON SALES REPORT
# =====================================================

@main.route("/sales_report")
def sales_report():
    if not manager_required():
        return redirect(url_for("main.login"))

    sales_data = []
    users = User.query.filter_by(role="Salesperson").all()

    for user in users:
        total_sales = db.session.query(db.func.sum(Ticket.ticket_price)).join(Sale).filter(
            Sale.salesperson_id == user.id,
            Ticket.status == "Booked"
        ).scalar() or 0

        commission = db.session.query(db.func.sum(Sale.commission)).filter(
            Sale.salesperson_id == user.id
        ).scalar() or 0

        sales_data.append({
            "salesperson": user,
            "sales": total_sales,
            "commission": commission
        })

    return render_template(
        "sales_report.html",
        sales_data=sales_data
    )


# =====================================================
# BALANCE SHEET
# =====================================================

@main.route("/balance_sheet/<int:show_id>")
def balance_sheet(show_id):
    if not manager_required() and not accounts_required():
        flash("Access denied", "danger")
        return redirect(url_for("main.login"))

    show = Show.query.get_or_404(show_id)

    revenue = db.session.query(db.func.sum(Ticket.ticket_price)).filter(
        Ticket.show_id == show.id,
        Ticket.status == "Booked"
    ).scalar() or 0

    expenses = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.show_id == show.id
    ).scalar() or 0

    profit = float(revenue) - float(expenses)
    expense_list = Expense.query.filter_by(show_id=show.id).all()

    return render_template(
        "balance_sheet.html",
        show=show,
        revenue=revenue,
        expenses=expenses,
        profit=profit,
        expense_list=expense_list
    )


# =====================================================
# LOGOUT
# =====================================================

@main.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("main.login"))