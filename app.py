"""CampusShare: a small campus item lending web application."""

import os
import sqlite3
from datetime import date, timedelta
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("CAMPUSSHARE_DB", os.path.join(BASE_DIR, "campusshare.db"))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-development-key-change-before-deployment")
app.config["DATABASE"] = DB_PATH


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE
        );
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
            category_id INTEGER NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            condition TEXT NOT NULL DEFAULT 'Good' CHECK(condition IN ('New', 'Good', 'Fair')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS loans (
            loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE RESTRICT,
            borrower_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
            requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            due_date TEXT NOT NULL,
            returned_at TEXT,
            CHECK(date(due_date) IS NOT NULL)
        );
        CREATE INDEX IF NOT EXISTS idx_items_category ON items(category_id);
        CREATE INDEX IF NOT EXISTS idx_loans_item_active ON loans(item_id, returned_at);
        CREATE INDEX IF NOT EXISTS idx_loans_borrower ON loans(borrower_id);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_one_active_loan_per_item
            ON loans(item_id) WHERE returned_at IS NULL;
    """)
    db.executemany("INSERT OR IGNORE INTO categories(name) VALUES (?)", [(x,) for x in ("Books", "Electronics", "Lab equipment", "Sports", "Other")])
    db.commit()


@app.before_request
def ensure_db():
    init_db()
    if session.get("user_id"):
        g.user = get_db().execute("SELECT user_id, username, email FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()
    else:
        g.user = None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def active_loan(item_id):
    return get_db().execute("SELECT loan_id FROM loans WHERE item_id = ? AND returned_at IS NULL", (item_id,)).fetchone()


@app.route("/")
def index():
    db = get_db()
    categories = db.execute("SELECT category_id, name FROM categories ORDER BY name").fetchall()
    query = request.args.get("q", "").strip()
    category_id = request.args.get("category", "").strip()
    sql = """SELECT i.item_id, i.name, i.description, i.condition, c.name AS category,
                    u.username AS owner, i.owner_id,
                    EXISTS(SELECT 1 FROM loans l WHERE l.item_id=i.item_id AND l.returned_at IS NULL) AS borrowed
             FROM items i JOIN users u ON u.user_id=i.owner_id
             JOIN categories c ON c.category_id=i.category_id WHERE 1=1"""
    params = []
    if query:
        sql += " AND (i.name LIKE ? OR i.description LIKE ?)"
        params.extend([f"%{query}%", f"%{query}%"])
    if category_id.isdigit():
        sql += " AND i.category_id = ?"
        params.append(int(category_id))
    sql += " ORDER BY i.created_at DESC, i.item_id DESC"
    items = db.execute(sql, params).fetchall()
    return render_template("index.html", items=items, categories=categories, query=query, selected_category=category_id)


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(username) > 40:
            flash("Username must be 3 to 40 characters.", "error")
        elif "@" not in email or len(email) > 254:
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        else:
            db = get_db()
            try:
                cursor = db.execute("INSERT INTO users(username, email, password_hash) VALUES (?, ?, ?)", (username, email, generate_password_hash(password)))
                db.commit()
                session.clear()
                session["user_id"] = cursor.lastrowid
                flash("Account created. Welcome to CampusShare!", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                db.rollback()
                flash("That username or email is already registered.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        user = get_db().execute("SELECT * FROM users WHERE username = ? OR email = ?", (identity, identity)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], request.form.get("password", "")):
            flash("Username/email or password was incorrect.", "error")
        else:
            session.clear()
            session["user_id"] = user["user_id"]
            flash("You are now logged in.", "success")
            return redirect(url_for("index"))
    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("index"))


@app.route("/items/new", methods=["GET", "POST"])
@login_required
def create_item():
    db = get_db()
    categories = db.execute("SELECT category_id, name FROM categories ORDER BY name").fetchall()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id", "")
        condition = request.form.get("condition", "Good")
        valid_category = category_id.isdigit() and db.execute("SELECT 1 FROM categories WHERE category_id=?", (int(category_id),)).fetchone()
        if not name or len(name) > 100:
            flash("Item name is required and must be at most 100 characters.", "error")
        elif not valid_category or condition not in ("New", "Good", "Fair"):
            flash("Choose a valid category and condition.", "error")
        else:
            db.execute("INSERT INTO items(owner_id, category_id, name, description, condition) VALUES (?, ?, ?, ?, ?)", (g.user["user_id"], int(category_id), name, description, condition))
            db.commit()
            flash("Item listed successfully.", "success")
            return redirect(url_for("index"))
    return render_template("item_form.html", item=None, categories=categories)


@app.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_item(item_id):
    db = get_db()
    item = db.execute("SELECT * FROM items WHERE item_id=?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    if item["owner_id"] != g.user["user_id"]:
        abort(403)
    categories = db.execute("SELECT category_id, name FROM categories ORDER BY name").fetchall()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category_id = request.form.get("category_id", "")
        condition = request.form.get("condition", "Good")
        valid_category = category_id.isdigit() and db.execute("SELECT 1 FROM categories WHERE category_id=?", (int(category_id),)).fetchone()
        if active_loan(item_id):
            flash("Return this item before editing its listing.", "error")
        elif not name or len(name) > 100 or not valid_category or condition not in ("New", "Good", "Fair"):
            flash("Enter a valid name, category, and condition.", "error")
        else:
            db.execute("UPDATE items SET name=?, description=?, category_id=?, condition=? WHERE item_id=?", (name, description, int(category_id), condition, item_id))
            db.commit()
            flash("Item listing updated.", "success")
            return redirect(url_for("index"))
    return render_template("item_form.html", item=item, categories=categories)


@app.post("/items/<int:item_id>/delete")
@login_required
def delete_item(item_id):
    db = get_db()
    item = db.execute("SELECT owner_id FROM items WHERE item_id=?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    if item["owner_id"] != g.user["user_id"]:
        abort(403)
    if db.execute("SELECT 1 FROM loans WHERE item_id=?", (item_id,)).fetchone():
        flash("Items with loan history cannot be deleted. You can edit the listing instead.", "error")
    else:
        db.execute("DELETE FROM items WHERE item_id=?", (item_id,))
        db.commit()
        flash("Item listing deleted.", "success")
    return redirect(url_for("index"))


@app.post("/items/<int:item_id>/borrow")
@login_required
def borrow_item(item_id):
    db = get_db()
    item = db.execute("SELECT owner_id FROM items WHERE item_id=?", (item_id,)).fetchone()
    if item is None:
        abort(404)
    if item["owner_id"] == g.user["user_id"]:
        flash("You cannot borrow your own item.", "error")
    elif active_loan(item_id):
        flash("That item has just been borrowed by someone else.", "error")
    else:
        due_date = (date.today() + timedelta(days=7)).isoformat()
        try:
            db.execute("INSERT INTO loans(item_id, borrower_id, due_date) VALUES (?, ?, ?)", (item_id, g.user["user_id"], due_date))
            db.commit()
            flash("Item borrowed. Please return it by " + due_date + ".", "success")
        except sqlite3.IntegrityError:
            db.rollback()
            flash("Could not create the loan. Please try again.", "error")
    return redirect(url_for("index"))


@app.post("/loans/<int:loan_id>/return")
@login_required
def return_item(loan_id):
    db = get_db()
    loan = db.execute("SELECT l.borrower_id, l.returned_at, i.owner_id FROM loans l JOIN items i ON i.item_id=l.item_id WHERE l.loan_id=?", (loan_id,)).fetchone()
    if loan is None:
        abort(404)
    if g.user["user_id"] not in (loan["borrower_id"], loan["owner_id"]):
        abort(403)
    if loan["returned_at"] is None:
        db.execute("UPDATE loans SET returned_at=CURRENT_TIMESTAMP WHERE loan_id=?", (loan_id,))
        db.commit()
        flash("Item marked as returned.", "success")
    return redirect(url_for("loans"))


@app.route("/loans")
@login_required
def loans():
    db = get_db()
    borrowed = db.execute("""SELECT l.loan_id, l.requested_at, l.due_date, l.returned_at, i.name AS item_name, u.username AS owner
                            FROM loans l JOIN items i ON i.item_id=l.item_id JOIN users u ON u.user_id=i.owner_id
                            WHERE l.borrower_id=? ORDER BY l.returned_at IS NOT NULL, l.requested_at DESC""", (g.user["user_id"],)).fetchall()
    lent = db.execute("""SELECT l.loan_id, l.requested_at, l.due_date, l.returned_at, i.name AS item_name, u.username AS borrower
                         FROM loans l JOIN items i ON i.item_id=l.item_id JOIN users u ON u.user_id=l.borrower_id
                         WHERE i.owner_id=? ORDER BY l.returned_at IS NOT NULL, l.requested_at DESC""", (g.user["user_id"],)).fetchall()
    return render_template("loans.html", borrowed=borrowed, lent=lent)


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
