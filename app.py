from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
import os, sqlite3
from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps

# ---------------- CONFIG ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["UPLOAD_FOLDER"] = "uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
DB_PATH = "app_data.db"
ALLOWED_RESUME = {"pdf", "doc", "docx"}


# ---------------- DB UTIL -----------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT UNIQUE, phone TEXT,
        password_hash TEXT, photo TEXT, created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS employees(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT, phone TEXT,
        role TEXT, department TEXT,
        address TEXT, salary_group TEXT,
        photo TEXT, resume TEXT,
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER, date TEXT, status TEXT,
        note TEXT, created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS departments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS roles(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE
    )""")
    conn.commit()
    conn.close()


init_db()


# ---------------- AUTH HELPERS ----------------
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrap


# ---------------- ROUTES ----------------
@app.route("/")
def home():
    return redirect(url_for("dashboard")) if session.get("user_id") else redirect(url_for("login"))

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        # Basic validation -> return template on failure so flash shows there
        if not name or not email or not password:
            flash("Please fill in all required fields.", "warning")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        try:
            conn = get_db()
            conn.execute("""
                INSERT INTO users (name,email,phone,password_hash,created_at)
                VALUES (?,?,?,?,?)
            """, (name, email, phone, generate_password_hash(password), datetime.utcnow().isoformat()))
            conn.commit()
            conn.close()
        except sqlite3.IntegrityError:
            flash("Email already registered!", "danger")
            return render_template("register.html")
        except Exception as e:
            flash("Registration failed: " + str(e), "danger")
            return render_template("register.html")

        flash("Registered successfully! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter email and password.", "warning")
            return render_template("login.html")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()

        if not user:
            flash("No account found with this email.", "danger")
            return render_template("login.html")

        if not check_password_hash(user["password_hash"], password):
            flash("Incorrect password. Please try again.", "danger")
            return render_template("login.html")

        # Success -> set session and redirect
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        session["user_photo"] = user["photo"]
        flash(f"Welcome, {user['name']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    total_emp = conn.execute("SELECT COUNT(*) as c FROM employees").fetchone()["c"]
    present = conn.execute("SELECT COUNT(*) as c FROM attendance WHERE date=? AND status='Present'",
                           (date.today().isoformat(),)).fetchone()["c"]
    absent = conn.execute("SELECT COUNT(*) as c FROM attendance WHERE date=? AND status='Absent'",
                           (date.today().isoformat(),)).fetchone()["c"]
    recent = conn.execute("SELECT name,role,created_at FROM employees ORDER BY id DESC LIMIT 5").fetchall()
    conn.close()
    return render_template("dashboard.html", total_emp=total_emp, present=present, absent=absent,
                           recent=recent, date=date)


# ---------------- EMPLOYEES ----------------
@app.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    conn = get_db()

    # --- Handle Delete ---
    if request.method == "POST" and request.form.get("delete_id"):
        try:
            did = int(request.form["delete_id"])
            row = conn.execute("SELECT photo,resume FROM employees WHERE id=?", (did,)).fetchone()
            if row:
                for col in ("photo", "resume"):
                    if row[col]:
                        path = os.path.join(app.config["UPLOAD_FOLDER"], row[col])
                        if os.path.exists(path):
                            os.remove(path)
            conn.execute("DELETE FROM employees WHERE id=?", (did,))
            conn.commit()
            flash("Employee deleted successfully.", "info")
        except Exception as e:
            flash("Failed to delete employee: " + str(e), "danger")
        return redirect(url_for("employees"))

    # --- Fetch Predefined Roles/Departments ---
    departments = conn.execute("SELECT name FROM departments ORDER BY name").fetchall()
    roles = conn.execute("SELECT name FROM roles ORDER BY name").fetchall()

    # --- Handle Add Employee ---
    if request.method == "POST" and not request.form.get("delete_id"):
        try:
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            role = request.form.get("role", "").strip()
            dept = request.form.get("department", "").strip()
            address = request.form.get("address", "").strip()
            salary = request.form.get("salary_group", "").strip()
            photo, resume = None, None

            # photo upload
            if "photo" in request.files and request.files["photo"].filename:
                p = request.files["photo"]
                filename = "photo_" + secure_filename(p.filename)
                p.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                photo = filename

            # resume upload
            if "resume" in request.files and request.files["resume"].filename:
                r = request.files["resume"]
                ext = r.filename.rsplit(".", 1)[-1].lower()
                if ext in ALLOWED_RESUME:
                    res_name = "resume_" + secure_filename(r.filename)
                    r.save(os.path.join(app.config["UPLOAD_FOLDER"], res_name))
                    resume = res_name
                else:
                    flash("Resume must be PDF/DOC/DOCX.", "warning")

            conn.execute("""
                INSERT INTO employees (name,email,phone,role,department,address,salary_group,photo,resume,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (name, email, phone, role, dept, address, salary, photo, resume, datetime.utcnow().isoformat()))
            conn.commit()
            flash("Employee added successfully!", "success")
        except Exception as e:
            flash("Failed to add employee: " + str(e), "danger")

        return redirect(url_for("employees"))

    # --- Show Employees ---
    emps = conn.execute("SELECT * FROM employees ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("employees.html", employees=emps, departments=departments, roles=roles)


# ---------------- ATTENDANCE ----------------
@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():
    conn = get_db()
    if request.method == "POST":
        emp_id = request.form.get("employee_id")
        status = request.form.get("status", "Present")
        note = request.form.get("note", "").strip()
        dt = request.form.get("date") or date.today().isoformat()

        if not emp_id:
            flash("Please select an employee.", "warning")
            conn.close()
            return redirect(url_for("attendance"))

        exists = conn.execute("SELECT id FROM attendance WHERE employee_id=? AND date=?", (emp_id, dt)).fetchone()
        if exists:
            flash("Attendance already marked for this date.", "info")
        else:
            conn.execute("""
                INSERT INTO attendance(employee_id,date,status,note,created_at)
                VALUES(?,?,?,?,?)
            """, (emp_id, dt, status, note, datetime.utcnow().isoformat()))
            conn.commit()
            flash("Attendance recorded successfully.", "success")

        conn.close()
        return redirect(url_for("attendance"))

    logs = conn.execute("""
        SELECT a.*, e.name FROM attendance a
        LEFT JOIN employees e ON e.id=a.employee_id
        ORDER BY a.date DESC, a.id DESC
    """).fetchall()
    employees = conn.execute("SELECT id,name FROM employees ORDER BY name").fetchall()
    conn.close()
    return render_template("attendance.html", logs=logs, employees=employees, date=date)


# ---------------- PROFILE ----------------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            if "photo" in request.files and request.files["photo"].filename:
                f = request.files["photo"]
                filename = "profile_" + secure_filename(f.filename)
                f.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                conn.execute("UPDATE users SET name=?, phone=?, photo=? WHERE id=?",
                             (name, phone, filename, session["user_id"]))
                session["user_photo"] = filename
            else:
                conn.execute("UPDATE users SET name=?, phone=? WHERE id=?", (name, phone, session["user_id"]))
            conn.commit()
            flash("Profile updated successfully.", "success")
        except Exception as e:
            flash("Failed to update profile: " + str(e), "danger")
        return redirect(url_for("profile"))

    conn.close()
    return render_template("profile.html", user=user)


# ---------------- UPLOAD FILE SERVE ----------------
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ---------------- DEPARTMENTS & ROLES ----------------
@app.route("/roles", methods=["GET", "POST"])
@login_required
def roles():
    conn = get_db()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS departments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)")
    c.execute("CREATE TABLE IF NOT EXISTS roles (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)")
    conn.commit()

    if request.method == "POST":
        rtype = request.form.get("type")
        name = request.form.get("name", "").strip()
        delete_id = request.form.get("delete_id")

        try:
            if delete_id:
                table = "departments" if rtype == "department" else "roles"
                c.execute(f"DELETE FROM {table} WHERE id=?", (delete_id,))
                flash("Deleted successfully.", "info")
            elif name:
                table = "departments" if rtype == "department" else "roles"
                c.execute(f"INSERT OR IGNORE INTO {table} (name) VALUES (?)", (name,))
                flash("Added successfully.", "success")
            conn.commit()
        except Exception as e:
            flash("Error: " + str(e), "danger")
        return redirect(url_for("roles"))

    departments = c.execute("SELECT * FROM departments ORDER BY name").fetchall()
    roles = c.execute("SELECT * FROM roles ORDER BY name").fetchall()
    conn.close()
    return render_template("roles.html", departments=departments, roles=roles)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
