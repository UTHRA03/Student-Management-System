
from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
import mysql.connector
from mysql.connector import IntegrityError
from functools import wraps

app = Flask(__name__)
app.secret_key = "sms_new_secret_2026_fixed"   # changed — clears old broken sessions

ADMIN_USERNAME = "Uthra"
ADMIN_EMAIL    = "uthradevi2004@gmail.com"
ADMIN_PASSWORD = "Uthra@2004"


def get_db():
    return mysql.connector.connect(
        host="localhost", user="root",
        password="Uthra@0310", database="student"
    )


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def clean_student_row(s):
    s = list(s)
    s[1]  = str(s[1]  or "").strip()
    s[2]  = str(s[2]  or "").strip()
    s[3]  = str(s[3]  or "").strip()
    s[4]  = str(s[4]  or "").strip()
    s[5]  = str(s[5]  or "").strip().upper().replace(" ", "")
    s[6]  = int(s[6]  or 0)
    s[7]  = str(s[7]  or "").strip()
    s[8]  = str(s[8]  or "").strip()
    s[9]  = str(s[9]  or "").strip()
    s[10] = int(s[10] or 0)
    return s


def get_dashboard_data(cursor):
    cursor.execute("SELECT COUNT(*) FROM student")
    total_students = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM student WHERE IsActive=1")
    active_students = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM student WHERE IsActive=0")
    inactive_students = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(DISTINCT Department) FROM student")
    total_departments = cursor.fetchone()[0]

    departments = ["IT", "CSE", "ECE", "EEE", "MECH", "CIVIL"]
    dept_counts = {}
    for dept in departments:
        cursor.execute("SELECT COUNT(*) FROM student WHERE Department=%s", (dept,))
        dept_counts[dept] = cursor.fetchone()[0]

    year_counts = {}
    for y in ["1", "2", "3", "4"]:
        cursor.execute("SELECT COUNT(*) FROM student WHERE YearOfStudy=%s", (int(y),))
        year_counts[y] = cursor.fetchone()[0]

    cursor.execute("SELECT Name, Department, RegisterNumber FROM student ORDER BY id DESC LIMIT 5")
    recent_rows = cursor.fetchall()
    recent_students = [{"name": r[0], "department": r[1], "reg_no": r[2]} for r in recent_rows]

    return {
        "total_students":    total_students,
        "active_students":   active_students,
        "inactive_students": inactive_students,
        "total_departments": total_departments,
        "dept_counts":       dept_counts,
        "year_counts":       year_counts,
        "recent_students":   recent_students,
    }


# ── ROOT — always go to login first ──────────────────────────────────────────
@app.route("/")
def index():
    if session.get("logged_in"):
        return redirect(url_for("home"))
    return redirect(url_for("login"))


# ── LOGIN ─────────────────────────────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    # If already logged in, skip login page
    if session.get("logged_in"):
        return redirect(url_for("home"))

    error = None
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password   = request.form.get("password", "")
        if (identifier == ADMIN_USERNAME or identifier == ADMIN_EMAIL) and password == ADMIN_PASSWORD:
            session.clear()                      # clear any stale session data
            session["logged_in"] = True
            session["username"]  = ADMIN_USERNAME
            return redirect(url_for("home"))
        else:
            error = "Access Denied. Invalid username/email or password."
    return render_template("login.html", error=error)


# ── LOGOUT ────────────────────────────────────────────────────────────────────
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── FORGOT PASSWORD ───────────────────────────────────────────────────────────
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    step    = request.args.get("step", "email")
    message = None
    error   = None

    if request.method == "POST":
        action = request.form.get("action")

        if action == "verify_email":
            email = request.form.get("email", "").strip()
            if email == ADMIN_EMAIL:
                session["fp_email"] = email
                return redirect(url_for("forgot_password", step="reset"))
            else:
                error = "No admin account found with that email address."

        elif action == "reset_password":
            if not session.get("fp_email"):
                return redirect(url_for("forgot_password"))
            new_pw  = request.form.get("new_password", "")
            conf_pw = request.form.get("confirm_password", "")
            if len(new_pw) < 6:
                error = "Password must be at least 6 characters."
                step  = "reset"
            elif new_pw != conf_pw:
                error = "Passwords do not match."
                step  = "reset"
            else:
                session.pop("fp_email", None)
                message = "Password updated! Please log in with your new password."
                step    = "done"

    if step == "reset" and not session.get("fp_email"):
        return redirect(url_for("forgot_password"))

    return render_template("forgot_password.html", step=step, message=message, error=error)


# ── DASHBOARD ─────────────────────────────────────────────────────────────────
@app.route("/home")
@login_required
def home():
    db = get_db(); cursor = db.cursor()
    data = get_dashboard_data(cursor)
    db.close()
    return render_template("home.html", **data)


# ── REGISTER PAGE ─────────────────────────────────────────────────────────────
@app.route("/register")
@login_required
def register():
    return render_template("index.html")


# ── ABOUT PAGE ────────────────────────────────────────────────────────────────
@app.route("/about")
@login_required
def about():
    return render_template("about.html")


# ── SUBMIT NEW STUDENT ────────────────────────────────────────────────────────
@app.route("/submit", methods=["POST"])
@login_required
def submit():
    db = get_db(); cursor = db.cursor()
    sql = """INSERT INTO student
             (Name, RegisterNumber, Email, PhoneNumber, Department, YearOfStudy, Address)
             VALUES (%s,%s,%s,%s,%s,%s,%s)"""
    values = (
        request.form.get("name",           "").strip(),
        request.form.get("RegisterNumber", "").strip(),
        request.form.get("email",          "").strip(),
        request.form.get("phone",          "").strip(),
        request.form.get("department",     "").strip(),
        int(request.form.get("year", 1)),
        request.form.get("address",        "").strip()
    )
    try:
        cursor.execute(sql, values)
        db.commit()
    except IntegrityError:
        db.close()
        return "Email or Register Number already exists!"
    finally:
        db.close()
    return redirect(url_for("home"))


# ── VIEW ALL STUDENTS ─────────────────────────────────────────────────────────
@app.route("/view")
@login_required
def view():
    db = get_db(); cursor = db.cursor()
    cursor.execute("SELECT * FROM student")
    students = [clean_student_row(s) for s in cursor.fetchall()]
    data = get_dashboard_data(cursor)
    db.close()
    return render_template("view.html", students=students,
        current_date=datetime.now().strftime("%d %B %Y"),
        current_time=datetime.now().strftime("%I:%M %p"), **data)


# ── VIEW BY DEPARTMENT ────────────────────────────────────────────────────────
@app.route("/department/<department>")
@login_required
def department(department):
    db = get_db(); cursor = db.cursor()
    cursor.execute("SELECT * FROM student WHERE Department=%s", (department,))
    students = [clean_student_row(s) for s in cursor.fetchall()]
    data = get_dashboard_data(cursor)
    db.close()
    return render_template("view.html", students=students,
        current_date=datetime.now().strftime("%d %B %Y"),
        current_time=datetime.now().strftime("%I:%M %p"), **data)


# ── EDIT STUDENT ──────────────────────────────────────────────────────────────
@app.route("/edit/<int:id>")
@login_required
def edit(id):
    db = get_db(); cursor = db.cursor()
    cursor.execute("SELECT * FROM student WHERE id=%s", (id,))
    student = cursor.fetchone()
    db.close()
    return render_template("edit.html", s=student)


# ── UPDATE STUDENT ────────────────────────────────────────────────────────────
@app.route("/update/<int:id>", methods=["POST"])
@login_required
def update(id):
    db = get_db(); cursor = db.cursor()
    sql = """UPDATE student
             SET Name=%s, RegisterNumber=%s, Email=%s, PhoneNumber=%s,
                 Department=%s, YearOfStudy=%s, Address=%s,
                 modified_at=CURRENT_TIMESTAMP
             WHERE id=%s"""
    values = (
        request.form.get("name",           "").strip(),
        request.form.get("RegisterNumber", "").strip(),
        request.form.get("email",          "").strip(),
        request.form.get("phone",          "").strip(),
        request.form.get("department",     "").strip(),
        int(request.form.get("year", 1)),
        request.form.get("address",        "").strip(),
        id
    )
    cursor.execute(sql, values)
    db.commit()
    db.close()
    return redirect(url_for("view"))


# ── SOFT DELETE STUDENT ───────────────────────────────────────────────────────
@app.route("/delete/<int:id>")
@login_required
def delete(id):
    db = get_db(); cursor = db.cursor()
    cursor.execute(
        "UPDATE student SET IsActive=0, modified_at=CURRENT_TIMESTAMP WHERE id=%s", (id,)
    )
    db.commit()
    db.close()
    return redirect(url_for("view"))


# ── RUN ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)