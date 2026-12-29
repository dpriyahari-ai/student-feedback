"""VoiceBox — Student Problem Management System (Student & Faculty Portals)."""

import io
import uuid
from functools import wraps

import pandas as pd
from flask import (
    Flask,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

import config
import database
import seed_data

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH


def _allowed_image(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_IMAGE_EXTENSIONS


def _save_photo(file_storage) -> str:
    if not file_storage or not file_storage.filename:
        return ""
    if not _allowed_image(file_storage.filename):
        raise ValueError("Only image files (PNG, JPG, JPEG, GIF, WEBP) are allowed.")
    orig = secure_filename(file_storage.filename)
    ext = orig.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex[:14]}.{ext}"
    file_storage.save(config.UPLOADS_DIR / unique_name)
    return unique_name


# ---------------------------------------------------------------------------
# Role-Based Access Control Decorators (Student & Faculty ONLY)
# ---------------------------------------------------------------------------

def student_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "student" or not session.get("student_db_id"):
            flash("Please login with your Student ID and Name.", "warning")
            return redirect(url_for("student_login"))
        return view(*args, **kwargs)
    return wrapped


def faculty_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "faculty" or not session.get("faculty_id"):
            flash("Faculty login required.", "warning")
            return redirect(url_for("faculty_login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_globals():
    return {
        "education_subcategories": config.EDUCATION_SUBCATEGORIES,
        "main_categories": config.MAIN_CATEGORIES,
        "status_options": config.STATUS_OPTIONS,
        "departments": config.DEPARTMENTS,
        "semesters": config.SEMESTERS,
        "subjects": config.SUBJECTS,
        "current_role": session.get("role"),
        "current_student_name": session.get("student_name"),
        "current_student_id": session.get("student_id"),
        "current_faculty_name": session.get("faculty_name"),
    }


@app.after_request
def security_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error_403.html"), 403


@app.errorhandler(413)
def file_too_large(_e):
    flash("Uploaded photo is too large. Maximum allowed size is 5 MB.", "danger")
    return redirect(request.referrer or url_for("student_dashboard"))


# ---------------------------------------------------------------------------
# Public Landing & Shortcut Redirects
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/student")
def student_root():
    return redirect(url_for("student_dashboard" if session.get("role") == "student" else "student_login"))


@app.route("/faculty")
def faculty_root():
    return redirect(url_for("faculty_dashboard" if session.get("role") == "faculty" else "faculty_login"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Secure Photo Serving (Owner Student or Faculty ONLY)
# ---------------------------------------------------------------------------

@app.route("/uploads/<path:filename>")
def serve_upload(filename: str):
    role = session.get("role")
    if role not in ("student", "faculty"):
        abort(403)
    safe = secure_filename(filename)
    problem = database.get_problem_by_photo(safe)
    if not problem:
        abort(404)
    if role == "student" and problem["student_db_id"] != session.get("student_db_id"):
        abort(403)
    fpath = config.UPLOADS_DIR / safe
    if not fpath.exists():
        abort(404)
    return send_from_directory(str(config.UPLOADS_DIR), safe)


# ---------------------------------------------------------------------------
# Student Portal
# ---------------------------------------------------------------------------

@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        ok, msg, row = database.authenticate_student(
            request.form.get("student_id", ""),
            request.form.get("password", ""),
            request.form.get("full_name", ""),
        )
        if ok and row:
            session.clear()
            session["role"] = "student"
            session["student_db_id"] = row["id"]
            session["student_id"] = row["student_id"]
            session["student_name"] = row["full_name"]
            flash(msg, "success")
            return redirect(url_for("student_dashboard"))
        flash(msg, "danger")
    return render_template("student_auth.html", mode="login")


@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        pwd = request.form.get("password", "")
        cpwd = request.form.get("confirm_password", "")
        if pwd != cpwd:
            flash("Passwords do not match.", "danger")
            return render_template("student_auth.html", mode="register", form_data=request.form)
        ok, msg, row = database.register_student(
            student_id=request.form.get("student_id", ""),
            full_name=request.form.get("full_name", ""),
            password=pwd,
            department=request.form.get("department", "Computer Science"),
            semester=request.form.get("semester", "Semester 6"),
            email=request.form.get("email", ""),
        )
        if ok and row:
            session.clear()
            session["role"] = "student"
            session["student_db_id"] = row["id"]
            session["student_id"] = row["student_id"]
            session["student_name"] = row["full_name"]
            flash(msg, "success")
            return redirect(url_for("student_dashboard"))
        flash(msg, "danger")
        return render_template("student_auth.html", mode="register", form_data=request.form)
    return render_template("student_auth.html", mode="register")


@app.route("/student/dashboard")
@student_required
def student_dashboard():
    student = database.get_student_by_id(session["student_db_id"])
    if not student:
        session.clear()
        return redirect(url_for("student_login"))
    problems = database.get_problems_for_student(student["id"])
    stats = {
        "total": len(problems),
        "pending": sum(1 for p in problems if p["status"] == "Pending"),
        "in_progress": sum(1 for p in problems if p["status"] == "In Progress"),
        "resolved": sum(1 for p in problems if p["status"] == "Resolved"),
    }
    return render_template("student_dashboard.html", student=student, problems=problems, stats=stats)


@app.route("/student/submit", methods=["POST"])
@student_required
def student_submit():
    student = database.get_student_by_id(session["student_db_id"])
    if not student:
        session.clear()
        return redirect(url_for("student_login"))

    category = request.form.get("category", "Education Problems").strip()
    if category not in config.MAIN_CATEGORIES:
        category = "Education Problems"

    if category == "Education Problems":
        subcategory = request.form.get("subcategory", config.EDUCATION_SUBCATEGORIES[0]).strip()
        subject = request.form.get("subject", "").strip()
    else:
        subcategory = "Campus / Activity"
        subject = ""

    description = request.form.get("description", "").strip()
    if not description:
        flash("Please describe your problem before submitting.", "danger")
        return redirect(url_for("student_dashboard"))

    priority = request.form.get("priority", "Normal").strip()
    if priority not in ("Normal", "Critical"):
        priority = "Normal"
    emergency_note = request.form.get("emergency_note", "").strip()

    try:
        photo_filename = _save_photo(request.files.get("photo"))
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("student_dashboard"))

    pid = database.create_problem(
        student_row=student,
        category=category,
        subcategory=subcategory,
        subject=subject,
        description=description,
        photo_filename=photo_filename,
        priority=priority,
        emergency_note=emergency_note,
    )
    if priority == "Critical":
        flash(f"🚨 Emergency Problem #{pid} sent! Faculty have been notified immediately.", "danger")
    else:
        flash(f"Problem #{pid} submitted successfully! Status: Pending.", "success")
    return redirect(url_for("student_dashboard"))


@app.route("/student/profile/update", methods=["POST"])
@student_required
def student_update_profile():
    ok, msg = database.update_student_profile(
        session["student_db_id"],
        request.form.get("full_name", ""),
        request.form.get("department", "Computer Science"),
        request.form.get("semester", "Semester 6"),
        request.form.get("email", ""),
    )
    if ok:
        row = database.get_student_by_id(session["student_db_id"])
        if row:
            session["student_name"] = row["full_name"]
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("student_dashboard"))


@app.route("/student/problem/<int:problem_id>")
@student_required
def student_problem_detail(problem_id: int):
    p = database.get_problem_for_student(problem_id, session["student_db_id"])
    if not p:
        abort(403)
    return render_template("student_problem_detail.html", p=p)


@app.route("/student/problem/<int:problem_id>/edit", methods=["POST"])
@student_required
def student_edit_problem(problem_id: int):
    existing = database.get_problem_for_student(problem_id, session["student_db_id"])
    if not existing:
        abort(403)

    category = request.form.get("category", existing["category"]).strip()
    if category not in config.MAIN_CATEGORIES:
        category = existing["category"]
    if category == "Education Problems":
        subcategory = request.form.get("subcategory", config.EDUCATION_SUBCATEGORIES[0]).strip()
        subject = request.form.get("subject", "").strip()
    else:
        subcategory = "Campus / Activity"
        subject = ""

    description = request.form.get("description", "").strip()
    if not description:
        flash("Problem description cannot be empty.", "danger")
        return redirect(url_for("student_problem_detail", problem_id=problem_id))

    priority = request.form.get("priority", "Normal").strip()
    emergency_note = request.form.get("emergency_note", "").strip()

    new_photo = None
    photo_file = request.files.get("photo")
    if photo_file and photo_file.filename:
        try:
            new_photo = _save_photo(photo_file)
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("student_problem_detail", problem_id=problem_id))

    database.update_problem_by_student(
        problem_id=problem_id,
        student_db_id=session["student_db_id"],
        category=category,
        subcategory=subcategory,
        subject=subject,
        description=description,
        priority=priority,
        emergency_note=emergency_note,
        new_photo_filename=new_photo,
    )
    flash(f"Problem #{problem_id} updated successfully!", "success")
    return redirect(url_for("student_problem_detail", problem_id=problem_id))


@app.route("/student/problem/<int:problem_id>/delete", methods=["POST"])
@student_required
def student_delete_problem(problem_id: int):
    ok = database.delete_problem_by_student(problem_id, session["student_db_id"])
    if not ok:
        abort(403)
    flash(f"Problem #{problem_id} removed.", "info")
    return redirect(url_for("student_dashboard"))


# ---------------------------------------------------------------------------
# Faculty Portal (Login, Register, Dashboard, Students & Export)
# ---------------------------------------------------------------------------

@app.route("/faculty/login", methods=["GET", "POST"])
def faculty_login():
    if session.get("role") == "faculty":
        return redirect(url_for("faculty_dashboard"))
    if request.method == "POST":
        fac = database.verify_faculty(
            request.form.get("username", ""),
            request.form.get("password", ""),
        )
        if fac:
            session.clear()
            session["role"] = "faculty"
            session["faculty_id"] = fac["id"]
            session["faculty_name"] = fac["full_name"]
            session["faculty_dept"] = fac["department"]
            flash(f"Welcome, {fac['full_name']}!", "success")
            return redirect(url_for("faculty_dashboard"))
        flash("Invalid faculty credentials.", "danger")
    return render_template("faculty_auth.html", mode="login")


@app.route("/faculty/register", methods=["GET", "POST"])
def faculty_register():
    if session.get("role") == "faculty":
        return redirect(url_for("faculty_dashboard"))
    if request.method == "POST":
        pwd = request.form.get("password", "")
        cpwd = request.form.get("confirm_password", "")
        if pwd != cpwd:
            flash("Passwords do not match.", "danger")
            return render_template("faculty_auth.html", mode="register", form_data=request.form)
        ok, msg = database.create_faculty(
            username=request.form.get("username", ""),
            full_name=request.form.get("full_name", ""),
            password=pwd,
            department=request.form.get("department", "Computer Science"),
            email=request.form.get("email", ""),
        )
        if ok:
            fac = database.verify_faculty(request.form.get("username", ""), pwd)
            if fac:
                session.clear()
                session["role"] = "faculty"
                session["faculty_id"] = fac["id"]
                session["faculty_name"] = fac["full_name"]
                session["faculty_dept"] = fac["department"]
                flash("Faculty account created successfully!", "success")
                return redirect(url_for("faculty_dashboard"))
        flash(msg, "danger")
        return render_template("faculty_auth.html", mode="register", form_data=request.form)
    return render_template("faculty_auth.html", mode="register")


@app.route("/faculty/dashboard", methods=["GET", "POST"])
@faculty_required
def faculty_dashboard():
    if request.method == "POST":
        pid = request.form.get("problem_id", type=int)
        status = request.form.get("status", "Pending")
        response_text = request.form.get("response_text", "")
        if pid:
            database.update_problem_status(
                pid,
                status,
                response_text,
                f"{session.get('faculty_name', 'Faculty')} (Faculty)",
            )
            flash(f"Problem #{pid} updated to '{status}'.", "success")
        return redirect(url_for("faculty_dashboard", **request.args.to_dict()))

    category_f = request.args.get("category", "")
    status_f = request.args.get("status", "")
    priority_f = request.args.get("priority", "")
    search_q = request.args.get("q", "")
    show_cleared = request.args.get("show_cleared", "") == "1"
    fid = session["faculty_id"]

    problems = database.get_all_problems(
        category_f,
        status_f,
        search_q,
        priority_filter=priority_f,
        exclude_hidden_for_faculty=None if show_cleared else fid,
    )
    hidden_count = database.count_hidden_for_faculty(fid)
    notifications = database.get_faculty_notifications(fid)
    unread_count = sum(1 for n in notifications if not n["is_read"])
    stats = database.get_dashboard_stats()
    return render_template(
        "faculty_dashboard.html",
        problems=problems,
        stats=stats,
        notifications=notifications,
        unread_count=unread_count,
        hidden_count=hidden_count,
        show_cleared=show_cleared,
        filters={"category": category_f, "status": status_f, "priority": priority_f, "q": search_q},
        faculty_name=session.get("faculty_name"),
        faculty_dept=session.get("faculty_dept"),
    )


@app.route("/faculty/students")
@faculty_required
def faculty_students():
    students = database.get_all_students()
    return render_template(
        "faculty_students.html",
        students=students,
        faculty_name=session.get("faculty_name"),
        faculty_dept=session.get("faculty_dept"),
    )


@app.route("/faculty/export/problems")
@faculty_required
def faculty_export_csv():
    rows = database.get_all_problems()
    df = pd.DataFrame(rows) if rows else pd.DataFrame(
        columns=["id", "student_id", "student_name", "category", "subcategory", "subject", "priority", "emergency_note", "description", "photo_filename", "status", "response_text", "created_at"]
    )
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_problems_report.csv"},
    )


# ---------------------------------------------------------------------------
# Faculty Real-Time Emergency Notification & Quiet Clear APIs
# ---------------------------------------------------------------------------

@app.route("/faculty/api/notifications")
@faculty_required
def faculty_api_notifications():
    fid = session["faculty_id"]
    notifs = database.get_faculty_notifications(fid)
    unread = sum(1 for n in notifs if not n["is_read"])
    return jsonify({
        "unread_count": unread,
        "notifications": notifs,
        "max_id": max((n["id"] for n in notifs), default=0),
    })


@app.route("/faculty/api/notifications/read", methods=["POST"])
@faculty_required
def faculty_api_notifications_read():
    database.mark_notifications_read(session["faculty_id"])
    return jsonify({"ok": True})


@app.route("/faculty/api/notifications/<int:notif_id>/dismiss", methods=["POST"])
@faculty_required
def faculty_api_notification_dismiss(notif_id: int):
    database.dismiss_faculty_notification(session["faculty_id"], notif_id)
    return jsonify({"ok": True})


@app.route("/faculty/api/notifications/clear", methods=["POST"])
@faculty_required
def faculty_api_notifications_clear():
    database.dismiss_faculty_notification(session["faculty_id"], None)
    return jsonify({"ok": True})


@app.route("/faculty/problem/<int:problem_id>/hide", methods=["POST"])
@faculty_required
def faculty_hide_problem(problem_id: int):
    database.hide_problem_for_faculty(session["faculty_id"], problem_id)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": True, "hidden_count": database.count_hidden_for_faculty(session["faculty_id"])})
    flash(f"Problem #{problem_id} cleared from your view.", "info")
    return redirect(url_for("faculty_dashboard", **request.args.to_dict()))


@app.route("/faculty/problems/clear-resolved", methods=["POST"])
@faculty_required
def faculty_clear_resolved():
    cnt = database.hide_resolved_for_faculty(session["faculty_id"])
    flash(f"Cleared {cnt} resolved problem(s) from your view.", "info")
    return redirect(url_for("faculty_dashboard"))


@app.route("/faculty/problems/restore", methods=["POST"])
@faculty_required
def faculty_restore_problems():
    database.restore_hidden_for_faculty(session["faculty_id"])
    flash("Restored all cleared problems back to your dashboard.", "success")
    return redirect(url_for("faculty_dashboard"))


# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------

def bootstrap():
    database.init_db()
    seed_data.seed_all()


bootstrap()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
