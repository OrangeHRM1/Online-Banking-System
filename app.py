from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import check_password_hash
from config import Config
from database import get_db, close_db, init_db
from security import login_required, roles_required
from services import create_user, transfer_funds, seed_demo_data

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()
    seed_demo_data(app)

    @app.context_processor
    def inject_user():
        return {"current_user": session}

    @app.route("/")
    def index():
        return redirect(url_for("dashboard")) if session.get("user_id") else redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if not full_name or not username or len(password) < 8:
                flash("Enter all fields. Password must be at least 8 characters.", "danger")
            else:
                try:
                    create_user(full_name, username, password)
                    flash("Registration successful. You can now log in.", "success")
                    return redirect(url_for("login"))
                except Exception:
                    get_db().rollback()
                    flash("Username already exists or registration failed.", "danger")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE username=? AND is_active=1", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["full_name"] = user["full_name"]
                session["role"] = user["role"]
                flash(f"Welcome, {user['full_name']}!", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()
        user_id = session["user_id"]
        if session["role"] in ("admin", "employee", "management"):
            accounts = db.execute(
                """SELECT a.*, u.full_name FROM accounts a JOIN users u ON u.id=a.user_id
                   ORDER BY a.id DESC LIMIT 10"""
            ).fetchall()
        else:
            accounts = db.execute("SELECT * FROM accounts WHERE user_id=?", (user_id,)).fetchall()
        return render_template("dashboard.html", accounts=accounts)

    @app.route("/account")
    @login_required
    def account():
        db = get_db()
        if session["role"] in ("admin", "employee", "management"):
            accounts = db.execute(
                "SELECT a.*, u.full_name FROM accounts a JOIN users u ON u.id=a.user_id"
            ).fetchall()
        else:
            accounts = db.execute("SELECT * FROM accounts WHERE user_id=?", (session["user_id"],)).fetchall()
        return render_template("accounts.html", accounts=accounts)

    @app.route("/transfer", methods=["GET", "POST"])
    @roles_required("customer")
    def transfer():
        db = get_db()
        accounts = db.execute(
            "SELECT * FROM accounts WHERE user_id=? AND status='active'", (session["user_id"],)
        ).fetchall()
        if request.method == "POST":
            try:
                amount = round(float(request.form.get("amount", "0")), 2)
                transfer_funds(
                    session["user_id"],
                    int(request.form.get("source_account_id")),
                    request.form.get("destination_number", ""),
                    amount
                )
                flash("Transfer completed successfully.", "success")
                return redirect(url_for("history"))
            except (ValueError, TypeError) as exc:
                flash(str(exc) or "Invalid transfer details.", "danger")
            except Exception:
                flash("Transfer failed. No balances were changed.", "danger")
        return render_template("transfer.html", accounts=accounts)

    @app.route("/history")
    @login_required
    def history():
        db = get_db()
        if session["role"] in ("admin", "employee", "management"):
            rows = db.execute(
                """SELECT t.*, s.account_number AS source_number,
                          d.account_number AS destination_number
                   FROM transactions t
                   JOIN accounts s ON s.id=t.source_account_id
                   JOIN accounts d ON d.id=t.destination_account_id
                   ORDER BY t.id DESC"""
            ).fetchall()
        else:
            rows = db.execute(
                """SELECT t.*, s.account_number AS source_number,
                          d.account_number AS destination_number
                   FROM transactions t
                   JOIN accounts s ON s.id=t.source_account_id
                   JOIN accounts d ON d.id=t.destination_account_id
                   WHERE s.user_id=? OR d.user_id=?
                   ORDER BY t.id DESC""",
                (session["user_id"], session["user_id"])
            ).fetchall()
        return render_template("history.html", transactions=rows)

    @app.route("/cheques", methods=["GET", "POST"])
    @roles_required("customer")
    def cheques():
        db = get_db()
        accounts = db.execute("SELECT * FROM accounts WHERE user_id=?", (session["user_id"],)).fetchall()
        if request.method == "POST":
            account_id = request.form.get("account_id")
            details = request.form.get("details", "").strip()
            owned = db.execute(
                "SELECT id FROM accounts WHERE id=? AND user_id=?", (account_id, session["user_id"])
            ).fetchone()
            if owned and details:
                db.execute(
                    "INSERT INTO cheque_requests(user_id, account_id, details) VALUES(?,?,?)",
                    (session["user_id"], account_id, details)
                )
                db.commit()
                flash("Cheque book request submitted.", "success")
            else:
                flash("Please select your account and enter request details.", "danger")
        requests_list = db.execute(
            "SELECT * FROM cheque_requests WHERE user_id=? ORDER BY id DESC", (session["user_id"],)
        ).fetchall()
        return render_template("cheques.html", accounts=accounts, requests_list=requests_list)

    @app.route("/staff/requests", methods=["GET", "POST"])
    @roles_required("employee", "admin")
    def staff_requests():
        db = get_db()
        if request.method == "POST":
            request_id = request.form.get("request_id")
            status = request.form.get("status")
            if status in ("Approved", "Rejected", "Completed"):
                db.execute("UPDATE cheque_requests SET status=? WHERE id=?", (status, request_id))
                db.commit()
                flash("Request status updated.", "success")
        rows = db.execute(
            """SELECT cr.*, u.full_name, a.account_number FROM cheque_requests cr
               JOIN users u ON u.id=cr.user_id JOIN accounts a ON a.id=cr.account_id
               ORDER BY cr.id DESC"""
        ).fetchall()
        return render_template("staff_requests.html", requests_list=rows)

    @app.route("/staff/customers", methods=["GET", "POST"])
    @roles_required("employee", "admin")
    def staff_customers():
        db = get_db()
        if request.method == "POST":
            customer_id = request.form.get("customer_id")
            active = request.form.get("active") == "1"
            db.execute("UPDATE users SET is_active=? WHERE id=? AND role='customer'",
                       (1 if active else 0, customer_id))
            db.commit()
            flash("Customer status updated.", "success")
        customers = db.execute(
            """SELECT u.id, u.full_name, u.username, u.is_active, a.account_number, a.balance, a.status
               FROM users u LEFT JOIN accounts a ON a.user_id=u.id
               WHERE u.role='customer' ORDER BY u.id"""
        ).fetchall()
        return render_template("customers.html", customers=customers)

    @app.route("/admin/users", methods=["GET", "POST"])
    @roles_required("admin")
    def admin_users():
        db = get_db()
        if request.method == "POST":
            user_id = request.form.get("user_id")
            role = request.form.get("role")
            if role in ("customer", "employee", "admin", "management") and int(user_id) != session["user_id"]:
                db.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
                db.commit()
                flash("User role updated.", "success")
        users = db.execute("SELECT id, full_name, username, role, is_active FROM users ORDER BY id").fetchall()
        return render_template("admin_users.html", users=users)

    @app.route("/reports")
    @roles_required("management", "admin", "employee")
    def reports():
        db = get_db()
        totals = db.execute(
            """SELECT COUNT(*) AS transaction_count, COALESCE(SUM(amount),0) AS total_transferred
               FROM transactions WHERE status='completed'"""
        ).fetchone()
        customer_count = db.execute("SELECT COUNT(*) AS n FROM users WHERE role='customer'").fetchone()["n"]
        pending = db.execute("SELECT COUNT(*) AS n FROM cheque_requests WHERE status='Pending'").fetchone()["n"]
        return render_template("reports.html", totals=totals, customer_count=customer_count, pending=pending)

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
