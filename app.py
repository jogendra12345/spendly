import sqlite3
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

from database.db import get_db, init_db, seed_db, CATEGORIES

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-in-production"  # tutorial project — no env config layer yet

with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            return render_template("register.html", error="Please fill in all fields.")

        if len(password) < 8:
            return render_template("register.html", error="Password must be at least 8 characters.")

        password_hash = generate_password_hash(password)

        conn = get_db()
        try:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, password_hash),
            )
            conn.commit()
            user_id = cursor.lastrowid
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Email already registered.")
        finally:
            conn.close()

        session["user_id"] = user_id
        session["user_name"] = name
        return redirect(url_for("profile"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            return render_template("login.html", error="Please fill in all fields.")

        conn = get_db()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,),
            ).fetchone()
        finally:
            conn.close()

        if not user or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="Invalid email or password.")

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        return redirect(url_for("profile"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


def _avatar_initials(name):
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _category_slug(category):
    return category.lower() if category in CATEGORIES else "default"


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    start_date = _parse_date(request.args.get("start"))
    end_date = _parse_date(request.args.get("end"))
    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date

    date_clause = ""
    date_params = []
    if start_date:
        date_clause += " AND date >= ?"
        date_params.append(start_date.isoformat())
    if end_date:
        date_clause += " AND date <= ?"
        date_params.append(end_date.isoformat())

    conn = get_db()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        stats = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
            "FROM expenses WHERE user_id = ?" + date_clause,
            (user_id, *date_params),
        ).fetchone()
        recent_rows = conn.execute(
            "SELECT amount, category, date, description FROM expenses "
            "WHERE user_id = ?" + date_clause + " ORDER BY date DESC, id DESC LIMIT 10",
            (user_id, *date_params),
        ).fetchall()
        category_rows = conn.execute(
            "SELECT category, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
            "FROM expenses WHERE user_id = ?" + date_clause + " "
            "GROUP BY category ORDER BY total DESC",
            (user_id, *date_params),
        ).fetchall()
    finally:
        conn.close()

    total = stats["total"]
    count = stats["count"]

    transactions = [
        {
            "date_display": datetime.strptime(row["date"], "%Y-%m-%d").strftime("%b %d, %Y"),
            "description": row["description"],
            "category": row["category"],
            "category_slug": _category_slug(row["category"]),
            "amount": row["amount"],
        }
        for row in recent_rows
    ]

    category_breakdown = [
        {
            "category": row["category"],
            "slug": _category_slug(row["category"]),
            "total": row["total"],
            "pct": round(row["total"] / total * 100) if total else 0,
        }
        for row in category_rows
    ]

    top_category = category_breakdown[0]["category"] if category_breakdown else None

    return render_template(
        "profile.html",
        user=user,
        total=total,
        count=count,
        initials=_avatar_initials(user["name"]),
        transactions=transactions,
        category_breakdown=category_breakdown,
        top_category=top_category,
        start=start_date.isoformat() if start_date else "",
        end=end_date.isoformat() if end_date else "",
        start_display=start_date.strftime("%b %d, %Y") if start_date else None,
        end_display=end_date.strftime("%b %d, %Y") if end_date else None,
    )


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
