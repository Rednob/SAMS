# Students’ Auditorium Management Software (SAMS)

## Project Description
SAMS is a web-based system developed to manage shows, seat bookings, ticket sales, cancellations, expenses, and financial reports for a college auditorium. It replaces the traditional manual system with a more efficient digital solution.

## Technologies Used
- Python (Flask)
- MySQL / SQLite
- HTML, CSS, Bootstrap
- Jinja2 Templating
- SQLAlchemy ORM

## Features

### Manager
- Create, edit, and delete shows
- Set balcony and ordinary seat prices
- Allocate complimentary/VIP seats
- View real-time booking statistics and occupancy
- View detailed reports and salesperson performance
- Access per-show balance sheets

### Salesperson
- View available shows
- Select seats from an interactive seat map
- Book tickets for customers (Name, Phone, Email)
- Print tickets/receipts
- Cancel tickets with automatic refund calculation based on policy
- View all sold tickets

### Accounts Clerk
- Record various expenses for shows
- View overall revenue, expenses, and profit
- Access financial summaries

### Cancellation Policy Implemented
- 3+ days before show → KES 5 deduction
- 1–3 days before show → KES 10 (Ordinary) / KES 15 (Balcony)
- Less than 1 day → 50% deduction

## User Roles
1. Manager
2. Salesperson
3. Accounts Clerk

## How to Run the Project

1. Clone or extract the project
2. Create a virtual environment:
   ```bash
   python -m venv venv