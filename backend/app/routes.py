import random
import string
import uuid
import os
from datetime import datetime, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

from werkzeug.utils import secure_filename
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app import db
from app.models import (
    User,
    Show,
    Seat,
    Ticket,
    Sale,
    Expense,
    ShowSalesperson,
    Conversation,
    ChatMessage
)

# =====================================================
# BLUEPRINT DEFINITION
# =====================================================

main = Blueprint("main", __name__)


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


def is_customer():
    return session.get("role") == "Customer"


def manager_required():
    return session.get("role") == "Manager"


def salesperson_required():
    return session.get("role") == "Salesperson"


def accounts_required():
    return session.get("role") == "Accounts Clerk"


def customer_required():
    return session.get("role") == "Customer"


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
# REGISTER (Staff)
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

        if request.form["role"] == "Salesperson":
            user.agent_name = request.form.get("agent_name", user.full_name)
            user.commission_rate = float(request.form.get("commission_rate", 5.00))
            user.is_active = True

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
# CUSTOMER REGISTER
# =====================================================

@main.route("/customer/register", methods=["GET", "POST"])
def customer_register():
    if request.method == "POST":
        email = request.form["email"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered", "danger")
            return redirect(url_for("main.customer_register"))

        user = User(
            full_name=request.form["full_name"],
            email=email,
            password=generate_password_hash(request.form["password"]),
            role="Customer",
            phone=request.form.get("phone", ""),
            is_active=True
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash("Account created successfully! Please login.", "success")
            return redirect(url_for("main.login"))
        except Exception as e:
            db.session.rollback()
            flash(f"Registration failed: {str(e)}", "danger")

    return render_template("customer_register.html")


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
            elif user.role == "Customer":
                return redirect(url_for("main.customer_dashboard"))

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
        
        team_count = ShowSalesperson.query.filter_by(
            show_id=show.id,
            is_active=True
        ).count()

        show_data.append({
            "show": show,
            "tickets": tickets,
            "revenue": revenue,
            "team_count": team_count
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
        ShowSalesperson.query.filter_by(show_id=id).delete()

        db.session.delete(show)
        db.session.commit()

        flash("Show deleted successfully", "success")
    except Exception:
        db.session.rollback()
        flash("Could not delete show", "danger")

    return redirect(url_for("main.manager"))


# =====================================================
# MANAGE SHOW TEAM
# =====================================================

@main.route("/manage_team/<int:show_id>")
def manage_team(show_id):
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))
    
    show = Show.query.get_or_404(show_id)
    
    assigned_ids = [m.salesperson_id for m in show.sales_team if m.is_active]
    available_salespersons = User.query.filter(
        User.role == "Salesperson",
        User.is_active == True
    )
    
    if assigned_ids:
        available_salespersons = available_salespersons.filter(~User.id.in_(assigned_ids))
    
    available_salespersons = available_salespersons.all()
    
    return render_template(
        "manage_team.html",
        show=show,
        available_salespersons=available_salespersons
    )


# =====================================================
# ADD SALESPERSON TO SHOW
# =====================================================

@main.route("/add_salesperson_to_show/<int:show_id>", methods=["POST"])
def add_salesperson_to_show(show_id):
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))
    
    salesperson_id = request.form.get("salesperson_id")
    
    if not salesperson_id:
        flash("Please select a salesperson", "warning")
        return redirect(url_for("main.manage_team", show_id=show_id))
    
    existing = ShowSalesperson.query.filter_by(
        show_id=show_id,
        salesperson_id=salesperson_id,
        is_active=True
    ).first()
    
    if existing:
        flash("Salesperson already assigned to this show", "warning")
        return redirect(url_for("main.manage_team", show_id=show_id))
    
    inactive = ShowSalesperson.query.filter_by(
        show_id=show_id,
        salesperson_id=salesperson_id,
        is_active=False
    ).first()
    
    if inactive:
        inactive.is_active = True
        inactive.assigned_date = datetime.utcnow()
        db.session.commit()
        flash("Salesperson re-assigned to show successfully!", "success")
        return redirect(url_for("main.manage_team", show_id=show_id))
    
    assignment = ShowSalesperson(
        show_id=show_id,
        salesperson_id=salesperson_id,
        is_active=True,
        tickets_sold=0,
        total_revenue=0,
        commission_earned=0
    )
    
    db.session.add(assignment)
    db.session.commit()
    
    flash("Salesperson added to team successfully!", "success")
    return redirect(url_for("main.manage_team", show_id=show_id))


# =====================================================
# REMOVE SALESPERSON FROM SHOW
# =====================================================

@main.route("/remove_salesperson_from_show/<int:show_id>/<int:member_id>", methods=["POST"])
def remove_salesperson_from_show(show_id, member_id):
    if not is_manager():
        flash("Manager access required", "danger")
        return redirect(url_for("main.login"))
    
    member = ShowSalesperson.query.get_or_404(member_id)
    member.is_active = False
    db.session.commit()
    
    flash("Salesperson removed from show team", "success")
    return redirect(url_for("main.manage_team", show_id=show_id))


# =====================================================
# SALESPERSON DASHBOARD
# =====================================================

@main.route("/salesperson")
def salesperson():
    if not is_salesperson():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))
    
    # Get shows this salesperson is assigned to
    assignments = ShowSalesperson.query.filter_by(
        salesperson_id=session["user_id"],
        is_active=True
    ).all()
    
    show_ids = [a.show_id for a in assignments]
    shows = Show.query.filter(Show.id.in_(show_ids), Show.status == "Active").all()
    
    # Get all tickets sold by this salesperson
    tickets_sold = Ticket.query.join(Sale).filter(
        Sale.salesperson_id == session["user_id"],
        Ticket.status == "Booked"
    ).order_by(Ticket.booking_date.desc()).all()
    
    # Group tickets by customer
    customers = {}
    for ticket in tickets_sold:
        customer_key = ticket.customer_email or ticket.customer_name
        if customer_key not in customers:
            customers[customer_key] = {
                'name': ticket.customer_name,
                'email': ticket.customer_email,
                'phone': ticket.customer_phone,
                'tickets': [],
                'total_spent': 0,
                'ticket_count': 0
            }
        customers[customer_key]['tickets'].append(ticket)
        customers[customer_key]['ticket_count'] += 1
        customers[customer_key]['total_spent'] += float(ticket.ticket_price)
    
    # Get total sales summary
    total_tickets_sold = len(tickets_sold)
    total_revenue = db.session.query(db.func.sum(Ticket.ticket_price)).join(Sale).filter(
        Sale.salesperson_id == session["user_id"],
        Ticket.status == "Booked"
    ).scalar() or 0
    
    total_commission = db.session.query(db.func.sum(Sale.commission)).filter(
        Sale.salesperson_id == session["user_id"]
    ).scalar() or 0
    
    return render_template(
        "salesperson.html",
        name=session["name"],
        shows=shows,
        customers=customers,
        total_tickets_sold=total_tickets_sold,
        total_revenue=total_revenue,
        total_commission=total_commission
    )


# =====================================================
# BOOK (Salesperson Seat Selection)
# =====================================================

@main.route("/book/<int:show_id>")
def book(show_id):
    if not is_salesperson():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))
    
    assignment = ShowSalesperson.query.filter_by(
        show_id=show_id,
        salesperson_id=session["user_id"],
        is_active=True
    ).first()
    
    if not assignment:
        flash("You are not assigned to this show", "danger")
        return redirect(url_for("main.salesperson"))

    show = Show.query.get_or_404(show_id)
    seats = Seat.query.filter_by(show_id=show_id).all()
    
    # Get the first available seat as default
    first_available_seat = Seat.query.filter_by(
        show_id=show_id,
        status='Available',
        is_complimentary=False
    ).first()
    
    # If no available seats, use the first seat (will show as booked)
    seat = first_available_seat if first_available_seat else seats[0] if seats else None

    return render_template(
        "booking.html",
        show=show,
        seat=seat,
        seats=seats,
        ticket_price=show.balcony_price if seat and seat.seat_type == "Balcony" else show.ordinary_price if seat else 0
    )


# =====================================================
# CREATE TICKET (Salesperson)
# =====================================================

@main.route("/ticket/<int:seat_id>", methods=["GET", "POST"])
def create_ticket(seat_id):
    if not salesperson_required():
        flash("Salesperson access required", "danger")
        return redirect(url_for("main.login"))

    seat = Seat.query.get_or_404(seat_id)
    show = Show.query.get_or_404(seat.show_id)
    
    assignment = ShowSalesperson.query.filter_by(
        show_id=show.id,
        salesperson_id=session["user_id"],
        is_active=True
    ).first()
    
    if not assignment:
        flash("You are not assigned to this show", "danger")
        return redirect(url_for("main.salesperson"))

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
            customer_name=request.form.get("customer_name") or request.form.get("spectator_name"),
            customer_email=request.form.get("customer_email") or request.form.get("spectator_email"),
            customer_phone=request.form.get("customer_phone") or request.form.get("spectator_phone"),
            ticket_price=price,
            status="Booked",
            booked_by=session["user_id"],
            booking_type="inperson"
        )

        db.session.add(ticket)
        db.session.commit()

        seat.status = "Booked"
        db.session.commit()

        # Generate QR Code
        try:
            from app.utils.qr_helper import generate_qr_code
            qr_code = generate_qr_code(ticket)
            ticket.qr_code = qr_code
            db.session.commit()
        except:
            pass

        commission = float(price) * 0.05
        
        sale = Sale(
            ticket_id=ticket.id,
            salesperson_id=session["user_id"],
            commission=commission,
            booking_method="inperson"
        )

        db.session.add(sale)
        db.session.commit()
        
        assignment.tickets_sold += 1
        assignment.total_revenue += float(price)
        assignment.commission_earned += commission
        db.session.commit()

        flash("Ticket sold successfully!", "success")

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
# CANCEL TICKET (Salesperson)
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
    
    if ticket.sale:
        assignment = ShowSalesperson.query.filter_by(
            show_id=show.id,
            salesperson_id=ticket.sale.salesperson_id,
            is_active=True
        ).first()
        
        if assignment:
            assignment.tickets_sold = max(0, assignment.tickets_sold - 1)
            assignment.total_revenue = max(0, assignment.total_revenue - float(ticket.ticket_price))
            assignment.commission_earned = max(0, assignment.commission_earned - float(ticket.sale.commission))

    db.session.commit()

    flash(f"Ticket cancelled. Refund KES {refund}", "success")
    return redirect(url_for("main.sold_tickets"))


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
# MANAGER REPORTS
# =====================================================

@main.route("/reports")
def reports():
    if not is_manager():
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
        
        team_count = ShowSalesperson.query.filter_by(show_id=show.id, is_active=True).count()
        team_revenue = db.session.query(db.func.sum(ShowSalesperson.total_revenue)).filter(
            ShowSalesperson.show_id == show.id,
            ShowSalesperson.is_active == True
        ).scalar() or 0

        show_reports.append({
            "show": show,
            "tickets": tickets_sold,
            "revenue": revenue,
            "occupancy": occupancy,
            "team_count": team_count,
            "team_revenue": team_revenue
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
    if not is_manager():
        flash("Manager access required", "danger")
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
        
        assignments = ShowSalesperson.query.filter_by(
            salesperson_id=user.id,
            is_active=True
        ).all()
        
        show_performance = []
        for assignment in assignments:
            show_performance.append({
                "show_name": assignment.show.show_name,
                "tickets_sold": assignment.tickets_sold,
                "revenue": assignment.total_revenue,
                "commission": assignment.commission_earned
            })

        sales_data.append({
            "salesperson": user,
            "sales": total_sales,
            "commission": commission,
            "show_performance": show_performance,
            "total_shows": len(assignments)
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
    if not is_manager() and not is_accounts():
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
# CUSTOMER DASHBOARD
# =====================================================

@main.route("/customer/dashboard")
def customer_dashboard():
    if not is_customer():
        flash("Please login as a customer", "warning")
        return redirect(url_for("main.login"))
    
    customer = User.query.get(session["user_id"])
    shows = Show.query.filter_by(status="Active").all()
    
    my_tickets = Ticket.query.filter_by(
        customer_email=customer.email,
        status="Booked"
    ).order_by(Ticket.booking_date.desc()).all()
    
    total_spent = db.session.query(db.func.sum(Ticket.ticket_price)).filter(
        Ticket.customer_email == customer.email,
        Ticket.status == "Booked"
    ).scalar() or 0
    
    upcoming_shows = 0
    for ticket in my_tickets:
        if ticket.show.show_date >= datetime.now().date():
            upcoming_shows += 1
    
    return render_template(
        "customer_dashboard.html",
        name=customer.full_name,
        shows=shows,
        my_tickets=my_tickets,
        total_spent=total_spent,
        upcoming_shows=upcoming_shows
    )


# =====================================================
# CUSTOMER BOOK SHOW WITH AI
# =====================================================

@main.route("/customer/book_show/<int:show_id>")
def customer_book_show(show_id):
    if not is_customer():
        flash("Please login as a customer", "warning")
        return redirect(url_for("main.login"))
    
    show = Show.query.get_or_404(show_id)
    
    team_members = ShowSalesperson.query.filter_by(
        show_id=show_id,
        is_active=True
    ).count()
    
    if team_members == 0:
        flash("No booking agents available for this show at the moment", "warning")
        return redirect(url_for("main.customer_dashboard"))
    
    existing_conversation = Conversation.query.filter_by(
        customer_id=session["user_id"],
        show_id=show_id,
        status='active'
    ).first()
    
    if existing_conversation:
        agent = User.query.get(existing_conversation.agent_id)
        messages = ChatMessage.query.filter_by(
            conversation_id=existing_conversation.id
        ).order_by(ChatMessage.created_at).all()
        
        return render_template(
            "ai_chat.html",
            show=show,
            agent=agent,
            conversation=existing_conversation,
            messages=messages
        )
    
    try:
        from app.ai_agent import AIBookingAgent
        ai_agent = AIBookingAgent(show_id, session["user_id"])
        messages = [ai_agent.conversation.messages[-1]]
        
        ai_agent.conversation.context = {
            "step": "welcome",
            "selected_show_id": show_id,
            "selected_seats": [],
            "selected_quantity": 0,
            "seat_type": None,
            "total_price": 0,
            "booking_confirmed": False
        }
        db.session.commit()
        
        return render_template(
            "ai_chat.html",
            show=show,
            agent=ai_agent.agent,
            conversation=ai_agent.conversation,
            messages=messages
        )
    except ValueError as e:
        flash(str(e), "danger")
        return redirect(url_for("main.customer_dashboard"))
    except Exception as e:
        print(f"Error starting chat: {str(e)}")
        import traceback
        traceback.print_exc()
        flash("Could not start chat. Please try again.", "danger")
        return redirect(url_for("main.customer_dashboard"))


# =====================================================
# CUSTOMER CHAT
# =====================================================

@main.route("/customer/chat", methods=["POST"])
def customer_chat():
    if not is_customer():
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        action = data.get("action")
        conversation_id = data.get("conversation_id")
        seat_id = data.get("seat_id")
        
        if not action or not conversation_id:
            return jsonify({"error": "Missing action or conversation_id"}), 400
        
        conversation = Conversation.query.get_or_404(conversation_id)
        
        if conversation.customer_id != session["user_id"]:
            return jsonify({"error": "Unauthorized"}), 403
        
        from app.ai_agent import AIBookingAgent
        
        ai_agent = AIBookingAgent(conversation.show_id, session["user_id"])
        ai_agent.conversation = conversation
        
        # Restore saved context
        if conversation.context:
            ai_agent.context = conversation.context
        
        # Process action
        if action == 'select_seat':
            response = ai_agent.process_action(action, {'seat_id': seat_id})
        else:
            response = ai_agent.process_action(action)
        
        # Save updated context
        conversation.context = ai_agent.context
        db.session.commit()
        
        # Prepare response
        response_data = {
            "message": response.get('message', ''),
            "intent": response.get('intent', ''),
            "options": response.get('options', {'type': 'default', 'options': []}),
            "context": {
                'step': ai_agent.context.get('step', 'welcome'),
                'selected_seats': ai_agent.context.get('selected_seats', []),
                'selected_quantity': len(ai_agent.context.get('selected_seats', [])),
                'seat_type': ai_agent.context.get('seat_type', ''),
                'total_price': ai_agent.context.get('total_price', 0),
                'booking_confirmed': ai_agent.context.get('booking_confirmed', False)
            }
        }
        
        # Add seat map if available
        if 'seat_map' in response:
            response_data['seat_map'] = response['seat_map']
        if 'selected_count' in response:
            response_data['selected_count'] = response['selected_count']
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Chat error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": str(e),
            "message": "Sorry, I encountered an error. Please try again."
        }), 500


# =====================================================
# CUSTOMER TICKETS
# =====================================================

@main.route("/customer/tickets")
def customer_tickets():
    if not is_customer():
        flash("Please login as a customer", "warning")
        return redirect(url_for("main.login"))
    
    customer = User.query.get(session["user_id"])
    tickets = Ticket.query.filter_by(
        customer_email=customer.email
    ).order_by(Ticket.booking_date.desc()).all()
    
    return render_template(
        "customer_tickets.html",
        tickets=tickets
    )


# =====================================================
# CUSTOMER TICKET DETAILS
# =====================================================

@main.route("/customer/ticket/<int:ticket_id>")
def customer_ticket(ticket_id):
    if not is_customer():
        flash("Please login as a customer", "warning")
        return redirect(url_for("main.login"))
    
    ticket = Ticket.query.get_or_404(ticket_id)
    
    customer = User.query.get(session["user_id"])
    if ticket.customer_email != customer.email:
        flash("You don't own this ticket", "danger")
        return redirect(url_for("main.customer_tickets"))
    
    show = Show.query.get_or_404(ticket.show_id)
    seat = Seat.query.get_or_404(ticket.seat_id)
    
    return render_template(
        "customer_ticket_details.html",
        ticket=ticket,
        show=show,
        seat=seat
    )


# =====================================================
# CUSTOMER CANCEL TICKET
# =====================================================

@main.route("/customer/cancel_ticket/<int:ticket_id>", methods=["POST"])
def customer_cancel_ticket(ticket_id):
    if not is_customer():
        flash("Please login as a customer", "warning")
        return redirect(url_for("main.login"))
    
    ticket = Ticket.query.get_or_404(ticket_id)
    
    customer = User.query.get(session["user_id"])
    if ticket.customer_email != customer.email:
        flash("You don't own this ticket", "danger")
        return redirect(url_for("main.customer_tickets"))
    
    if ticket.status == "Cancelled":
        flash("Ticket already cancelled", "warning")
        return redirect(url_for("main.customer_tickets"))
    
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
    
    if ticket.sale and ticket.booking_type in ['ai_guided', 'inperson']:
        assignment = ShowSalesperson.query.filter_by(
            show_id=show.id,
            salesperson_id=ticket.sale.salesperson_id,
            is_active=True
        ).first()
        
        if assignment:
            assignment.tickets_sold = max(0, assignment.tickets_sold - 1)
            assignment.total_revenue = max(0, assignment.total_revenue - float(ticket.ticket_price))
            assignment.commission_earned = max(0, assignment.commission_earned - float(ticket.sale.commission))
    
    db.session.commit()
    
    flash(f"Ticket cancelled. Refund KES {refund}", "success")
    return redirect(url_for("main.customer_tickets"))


# =====================================================
# LOGOUT
# =====================================================

@main.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("main.login"))