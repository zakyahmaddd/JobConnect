import os
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")
UPLOAD_FOLDER = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"pdf"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "jobconnect")
    )

def query(sql, params=(), one=False, commit=False):
    conn = db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        result = cur.fetchone() if one else cur.fetchall()
        if commit:
            conn.commit()
        return result
    finally:
        cur.close()
        conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Silakan masuk terlebih dahulu.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get("role") not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco

@app.context_processor
def inject_user():
    return {"current_user": session.get("name"), "current_role": session.get("role")}

@app.route("/")
def index():
    keyword = request.args.get("q", "").strip()
    location = request.args.get("location", "").strip()
    sql = """SELECT j.*, u.company_name FROM jobs j JOIN users u ON j.company_id=u.id
             WHERE j.status='active' AND j.deadline >= CURDATE()
             AND (%s='' OR j.title LIKE %s OR j.description LIKE %s OR j.category LIKE %s)
             AND (%s='' OR j.location LIKE %s)
             ORDER BY j.created_at DESC LIMIT 12"""
    like = f"%{keyword}%"
    jobs = query(sql, (keyword, like, like, like, location, f"%{location}%"))
    return render_template("index.html", jobs=jobs, q=keyword, location=location)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "candidate")
        company = request.form.get("company_name", "").strip()
        if not name or not email or len(password) < 8 or role not in ("candidate", "company"):
            flash("Periksa data. Password minimal 8 karakter.", "danger")
            return redirect(url_for("register"))
        exists = query("SELECT id FROM users WHERE email=%s", (email,), one=True)
        if exists:
            flash("Email sudah terdaftar.", "danger")
            return redirect(url_for("register"))
        query("""INSERT INTO users(name,email,password_hash,role,company_name)
                 VALUES(%s,%s,%s,%s,%s)""",
              (name,email,generate_password_hash(password),role,company or None), commit=True)
        flash("Akun berhasil dibuat. Silakan masuk.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = query("SELECT * FROM users WHERE email=%s", (email,), one=True)
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            flash("Selamat datang kembali!", "success")
            return redirect(url_for("dashboard"))
        flash("Email atau password tidak sesuai.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah keluar.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    role = session["role"]
    if role == "candidate":
        applications = query("""SELECT a.*,j.title,j.location,u.company_name FROM applications a
          JOIN jobs j ON a.job_id=j.id JOIN users u ON j.company_id=u.id
          WHERE a.candidate_id=%s ORDER BY a.applied_at DESC""", (session["user_id"],))
        return render_template("candidate_dashboard.html", applications=applications)
    if role == "company":
        jobs = query("""SELECT j.*, COUNT(a.id) AS applicants FROM jobs j
          LEFT JOIN applications a ON a.job_id=j.id WHERE j.company_id=%s
          GROUP BY j.id ORDER BY j.created_at DESC""", (session["user_id"],))
        return render_template("company_dashboard.html", jobs=jobs)
    users = query("SELECT COUNT(*) AS total FROM users", one=True)
    jobs = query("SELECT COUNT(*) AS total FROM jobs", one=True)
    apps = query("SELECT COUNT(*) AS total FROM applications", one=True)
    return render_template("admin_dashboard.html", users=users["total"], jobs=jobs["total"], apps=apps["total"])

@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    job = query("""SELECT j.*,u.company_name,u.name AS contact_name FROM jobs j
       JOIN users u ON j.company_id=u.id WHERE j.id=%s AND j.status='active'""", (job_id,), one=True)
    if not job:
        abort(404)
    applied = False
    if session.get("role") == "candidate":
        applied = bool(query("SELECT id FROM applications WHERE job_id=%s AND candidate_id=%s",
                             (job_id,session["user_id"]),one=True))
    return render_template("job_detail.html", job=job, applied=applied)

@app.route("/jobs/create", methods=["GET", "POST"])
@login_required
@role_required("company")
def create_job():
    if request.method == "POST":
        title = request.form.get("title","").strip()
        category = request.form.get("category","").strip()
        location = request.form.get("location","").strip()
        job_type = request.form.get("job_type","Full-time")
        salary = request.form.get("salary","").strip()
        description = request.form.get("description","").strip()
        requirements = request.form.get("requirements","").strip()
        deadline = request.form.get("deadline")
        if not all([title,category,location,description,deadline]):
            flash("Lengkapi semua kolom wajib.", "danger")
            return redirect(url_for("create_job"))
        query("""INSERT INTO jobs(company_id,title,category,location,job_type,salary,description,requirements,deadline)
                 VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
              (session["user_id"],title,category,location,job_type,salary or None,description,requirements,deadline),commit=True)
        flash("Lowongan berhasil dipublikasikan.", "success")
        return redirect(url_for("dashboard"))
    return render_template("job_form.html")

@app.route("/jobs/<int:job_id>/apply", methods=["POST"])
@login_required
@role_required("candidate")
def apply_job(job_id):
    job = query("SELECT id,deadline,status FROM jobs WHERE id=%s", (job_id,), one=True)
    if not job or job["status"] != "active":
        abort(404)
    if query("SELECT id FROM applications WHERE job_id=%s AND candidate_id=%s",
             (job_id,session["user_id"]),one=True):
        flash("Anda sudah melamar posisi ini.", "warning")
        return redirect(url_for("job_detail",job_id=job_id))
    file = request.files.get("cv")
    filename = None
    if file and file.filename:
        safe = secure_filename(file.filename)
        if not safe.lower().endswith(".pdf"):
            flash("CV harus berupa file PDF.", "danger")
            return redirect(url_for("job_detail",job_id=job_id))
        filename = f"{session['user_id']}_{job_id}_{safe}"
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    query("INSERT INTO applications(job_id,candidate_id,cv_filename,cover_letter) VALUES(%s,%s,%s,%s)",
          (job_id,session["user_id"],filename,request.form.get("cover_letter","").strip()),commit=True)
    flash("Lamaran berhasil dikirim.", "success")
    return redirect(url_for("dashboard"))

@app.route("/jobs/<int:job_id>/status", methods=["POST"])
@login_required
@role_required("company")
def update_job_status(job_id):
    status = request.form.get("status")
    if status not in ("active","closed"):
        abort(400)
    query("UPDATE jobs SET status=%s WHERE id=%s AND company_id=%s",
          (status,job_id,session["user_id"]),commit=True)
    flash("Status lowongan diperbarui.", "success")
    return redirect(url_for("dashboard"))

@app.route("/jobs/<int:job_id>/applicants")
@login_required
@role_required("company")
def applicants(job_id):
    owned = query("SELECT id,title FROM jobs WHERE id=%s AND company_id=%s",
                  (job_id,session["user_id"]),one=True)
    if not owned:
        abort(404)
    people = query("""SELECT a.*,u.name,u.email FROM applications a JOIN users u ON a.candidate_id=u.id
                    WHERE a.job_id=%s ORDER BY a.applied_at DESC""",(job_id,))
    return render_template("applicants.html", job=owned, people=people)

@app.route("/applications/<int:app_id>/status", methods=["POST"])
@login_required
@role_required("company")
def application_status(app_id):
    status = request.form.get("status")
    if status not in ("review","shortlisted","rejected","accepted"):
        abort(400)
    query("""UPDATE applications a JOIN jobs j ON a.job_id=j.id
             SET a.status=%s WHERE a.id=%s AND j.company_id=%s""",
          (status,app_id,session["user_id"]),commit=True)
    flash("Status kandidat diperbarui.", "success")
    return redirect(request.referrer or url_for("dashboard"))

@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, message="Anda tidak memiliki akses ke halaman ini."),403

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="Halaman atau data tidak ditemukan."),404

if __name__ == "__main__":
    app.run(debug=True)
