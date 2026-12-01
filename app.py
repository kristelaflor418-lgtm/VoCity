import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "vocity_secret_key_123"

def create_table():
    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    try:
        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN role TEXT DEFAULT 'resident'
        """)
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("""
            ALTER TABLE reports
            ADD COLUMN remarks TEXT
        """)
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("""
            ALTER TABLE proposals
            ADD COLUMN remarks TEXT
        """)
    except sqlite3.OperationalError:
        pass


    cursor.execute("""
        UPDATE users
        SET role = 'admin'
        WHERE email = 'admin@vocity.com'
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/get-started")
def get_started():
    return render_template("get_started.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("vocity.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        )
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["fullname"] = user[1]
            session["role"] = user[4]

            if user[4] == "admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("dashboard"))

        return "Invalid email or password!"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("dashboard.html")

@app.route("/reports", methods=["GET", "POST"])
def reports():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        location = request.form["location"]

        conn = sqlite3.connect("vocity.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO reports (user_id, title, description, location)
            VALUES (?, ?, ?, ?)
        """, (session["user_id"], title, description, location))

        conn.commit()
        conn.close()

        return "Report submitted successfully!"

    return render_template("reports.html")

@app.route("/proposals", methods=["GET", "POST"])
def proposals():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        location = request.form["location"]

        conn = sqlite3.connect("vocity.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO proposals (user_id, title, description, location)
            VALUES (?, ?, ?, ?)
        """, (session["user_id"], title, description, location))

        conn.commit()
        conn.close()

        return "Proposal submitted successfully!"

    return render_template("proposals.html") 

@app.route("/my-submissions")
def my_submissions():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM reports WHERE user_id = ?",
        (session["user_id"],)
    )
    reports = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM proposals WHERE user_id = ?",
        (session["user_id"],)
    )
    proposals = cursor.fetchall()

    conn.close()

    return render_template(
        "my_submissions.html",
        reports=reports,
        proposals=proposals
    )
@app.route("/admin-dashboard")
def admin_dashboard():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    return render_template("admin_dashboard.html")

@app.route("/admin-reports")
def admin_reports():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT reports.*, users.fullname
        FROM reports
        JOIN users ON reports.user_id = users.id
    """)

    reports = cursor.fetchall()
    conn.close()

    return render_template("admin_reports.html", reports=reports)

@app.route("/admin-proposals")
def admin_proposals():
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT proposals.*, users.fullname
        FROM proposals
        JOIN users ON proposals.user_id = users.id
    """)

    proposals = cursor.fetchall()
    conn.close()

    return render_template("admin_proposals.html", proposals=proposals)

 
@app.route("/update-report/<int:report_id>", methods=["POST"])
def update_report(report_id):
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    status = request.form["status"]
    remarks = request.form.get("remarks", "")

    allowed_statuses = [
        "Pending",
        "Under Review",
        "In Progress",
        "Resolved",
        "Rejected"
    ]

    if status not in allowed_statuses:
        return redirect(url_for("admin_reports"))

    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE reports
        SET status = ?, remarks = ?
        WHERE id = ?
    """, (status, remarks, report_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_reports"))
      
 
  
@app.route("/update-proposal/<int:proposal_id>", methods=["POST"])
def update_proposal(proposal_id):
    if "user_id" not in session or session.get("role") != "admin":
        return redirect(url_for("login"))

    status = request.form["status"]
    remarks = request.form.get("remarks", "")

    allowed_statuses = [
        "Pending",
        "Under Review",
        "Approved",
        "Rejected"
    ]

    if status not in allowed_statuses:
        return redirect(url_for("admin_proposals"))

    conn = sqlite3.connect("vocity.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE proposals
        SET status = ?, remarks = ?
        WHERE id = ?
    """, (status, remarks, proposal_id))

    conn.commit()
    conn.close()

    return redirect(url_for("admin_proposals"))



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        fullname = request.form["fullname"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect("vocity.db")
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (fullname, email, password) VALUES (?, ?, ?)",
                (fullname, email, hashed_password)
            )
            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            conn.close()
            return "Email already registered!"

    return render_template("register.html")
   
print(app.url_map)

if __name__ == "__main__":
    create_table()
    app.run(host="0.0.0.0", port=5000, debug=False)
