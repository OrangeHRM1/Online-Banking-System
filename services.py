import sqlite3
from database import get_db
from security import hash_password

def create_user(full_name, username, password, role="customer"):
    db = get_db()
    cur = db.execute(
        "INSERT INTO users (full_name, username, password_hash, role) VALUES (?, ?, ?, ?)",
        (full_name, username, hash_password(password), role)
    )
    user_id = cur.lastrowid
    account_number = f"100{user_id:09d}"
    db.execute(
        "INSERT INTO accounts (user_id, account_number, balance) VALUES (?, ?, 1000.00)",
        (user_id, account_number)
    )
    db.commit()
    return user_id

def transfer_funds(user_id, source_account_id, destination_number, amount):
    if amount <= 0:
        raise ValueError("Transfer amount must be greater than zero.")
    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        source = db.execute(
            "SELECT * FROM accounts WHERE id=? AND user_id=?",
            (source_account_id, user_id)
        ).fetchone()
        destination = db.execute(
            "SELECT * FROM accounts WHERE account_number=?",
            (destination_number.strip(),)
        ).fetchone()

        if not source or source["status"] != "active":
            raise ValueError("Source account was not found or is blocked.")
        if not destination or destination["status"] != "active":
            raise ValueError("Destination account was not found or is blocked.")
        if source["id"] == destination["id"]:
            raise ValueError("You cannot transfer money to the same account.")
        if source["balance"] < amount:
            raise ValueError("Insufficient balance.")

        db.execute("UPDATE accounts SET balance = balance - ? WHERE id=?", (amount, source["id"]))
        db.execute("UPDATE accounts SET balance = balance + ? WHERE id=?", (amount, destination["id"]))
        db.execute(
            """INSERT INTO transactions
               (source_account_id, destination_account_id, amount, description)
               VALUES (?, ?, ?, ?)""",
            (source["id"], destination["id"], amount, "Fund transfer")
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

def seed_demo_data(app):
    with app.app_context():
        from database import get_db, init_db
        from werkzeug.security import generate_password_hash
        init_db()
        db = get_db()
        demo = [
            ("System Admin", "admin", "Admin@123", "admin"),
            ("Bank Employee", "employee", "Employee@123", "employee"),
            ("Bank Manager", "manager", "Manager@123", "management"),
            ("Demo Customer", "customer", "Customer@123", "customer"),
            ("Second Customer", "customer2", "Customer2@123", "customer"),
            ("Yassa", "Yassa", "yassa22", "customer"),
            ("Youseff", "Youseff", "pass123", "customer"),
        ]
        for name, username, password, role in demo:
            exists = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            if not exists:
                cur = db.execute(
                    "INSERT INTO users(full_name, username, password_hash, role) VALUES(?,?,?,?)",
                    (name, username, generate_password_hash(password), role)
                )
                uid = cur.lastrowid
                db.execute(
                    "INSERT INTO accounts(user_id, account_number, balance) VALUES(?,?,?)",
                    (uid, f"100{uid:09d}", 5000.00 if role == "customer" else 0.00)
                )
        db.commit()
