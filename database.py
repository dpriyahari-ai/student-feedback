"""SQLite Database Layer for the Student Problem Management System."""

import re
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

import config


def validate_strong_password(password: str) -> tuple[bool, str]:
    """Enforce strong password: min 8 chars, upper, lower, digit, and special character."""
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter (A-Z)."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter (a-z)."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number (0-9)."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must contain at least one special character (e.g. @, #, $, !, %)."
    return True, ""


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_connection():
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # 1. Students table — UNIQUE student_id AND UNIQUE full_name (case-insensitive)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            department TEXT DEFAULT 'Computer Science',
            semester TEXT DEFAULT 'Semester 6',
            email TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            login_count INTEGER NOT NULL DEFAULT 0,
            last_login_at TEXT,
            created_at TEXT NOT NULL
        )
        """
    )

    # 2. Faculty table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS faculty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL,
            department TEXT DEFAULT 'Computer Science',
            email TEXT DEFAULT '',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    # 3. Admins table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    # 4. Problems table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_db_id INTEGER NOT NULL,
            student_id TEXT NOT NULL,
            student_name TEXT NOT NULL,
            category TEXT NOT NULL,
            subcategory TEXT DEFAULT '',
            subject TEXT DEFAULT '',
            description TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Normal',
            emergency_note TEXT DEFAULT '',
            photo_filename TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending',
            response_text TEXT DEFAULT '',
            responded_by TEXT DEFAULT '',
            updated_at TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (student_db_id) REFERENCES students(id) ON DELETE CASCADE
        )
        """
    )

    # Safe migrations for existing databases
    existing_cols = {r[1] for r in cur.execute("PRAGMA table_info(problems)").fetchall()}
    if "priority" not in existing_cols:
        cur.execute("ALTER TABLE problems ADD COLUMN priority TEXT NOT NULL DEFAULT 'Normal'")
    if "emergency_note" not in existing_cols:
        cur.execute("ALTER TABLE problems ADD COLUMN emergency_note TEXT DEFAULT ''")

    # 5. Per-faculty automatic emergency notifications
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS faculty_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            student_id TEXT NOT NULL,
            student_name TEXT NOT NULL,
            category TEXT NOT NULL,
            emergency_note TEXT DEFAULT '',
            description TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            is_dismissed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (faculty_id) REFERENCES faculty(id) ON DELETE CASCADE,
            FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
        )
        """
    )

    # 5. Per-faculty cleared/hidden problems (keeps Student records safe)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS faculty_hidden_problems (
            faculty_id INTEGER NOT NULL,
            problem_id INTEGER NOT NULL,
            hidden_at TEXT NOT NULL,
            PRIMARY KEY (faculty_id, problem_id),
            FOREIGN KEY (faculty_id) REFERENCES faculty(id) ON DELETE CASCADE,
            FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
        )
        """
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Student Auth & Persistence
# ---------------------------------------------------------------------------

def register_student(student_id: str, full_name: str, password: str, department: str = "Computer Science", semester: str = "Semester 6", email: str = ""):
    sid = " ".join(student_id.strip().upper().split())
    name = " ".join(full_name.strip().split())

    if len(sid) < 3:
        return False, "Student ID must be at least 3 characters.", None
    if len(name) < 2:
        return False, "Student Name must be at least 2 characters.", None
    ok_pw, pw_msg = validate_strong_password(password)
    if not ok_pw:
        return False, pw_msg, None

    conn = get_connection()
    if conn.execute("SELECT 1 FROM students WHERE student_id = ?", (sid,)).fetchone():
        conn.close()
        return False, f"Student ID '{sid}' is already registered. Please login instead.", None

    if conn.execute("SELECT 1 FROM students WHERE full_name = ?", (name,)).fetchone():
        conn.close()
        return False, f"Student Name '{name}' is already registered. Please login to your existing account.", None

    ts = now_str()
    try:
        cur = conn.execute(
            """
            INSERT INTO students
                (student_id, full_name, department, semester, email, password_hash, login_count, last_login_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (sid, name, department.strip() or "Computer Science", semester.strip() or "Semester 6", email.strip(), generate_password_hash(password), ts, ts),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM students WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.close()
        return True, "Account created! Welcome to the Student Problem Portal.", dict(row)
    except sqlite3.IntegrityError:
        conn.close()
        return False, "Student ID or Name already exists. Please login instead.", None


def authenticate_student(student_id: str, password: str, full_name: str = ""):
    """Authenticate an existing student using unique Student ID + Student Name + Password. Never creates a new account."""
    sid = " ".join(student_id.strip().upper().split())
    name = " ".join(full_name.strip().split())

    if not sid or not name or not password:
        return False, "Please enter Student ID, Student Name, and Password.", None

    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE student_id = ?", (sid,)).fetchone()
    if not row:
        conn.close()
        return False, f"No account found for Student ID '{sid}'. Please check for typos or register once.", None

    if " ".join(row["full_name"].strip().lower().split()) != name.lower():
        conn.close()
        return False, f"Student Name does not match the registered name for Student ID '{sid}'.", None

    if not check_password_hash(row["password_hash"], password):
        conn.close()
        return False, "Incorrect password. Please try again.", None

    ts = now_str()
    conn.execute("UPDATE students SET login_count = login_count + 1, last_login_at = ? WHERE id = ?", (ts, row["id"]))
    conn.commit()
    updated = conn.execute("SELECT * FROM students WHERE id = ?", (row["id"],)).fetchone()
    conn.close()
    return True, f"Welcome back, {updated['full_name']}!", dict(updated)


def update_student_profile(student_db_id: int, full_name: str, department: str, semester: str, email: str):
    """Allow a student to fix mistakes in their own profile details while keeping their unique Student ID."""
    name = " ".join(full_name.strip().split())
    if len(name) < 2:
        return False, "Student Name must be at least 2 characters."

    conn = get_connection()
    dup = conn.execute(
        "SELECT 1 FROM students WHERE full_name = ? AND id != ?",
        (name, student_db_id),
    ).fetchone()
    if dup:
        conn.close()
        return False, f"The name '{name}' is already registered by another student."

    conn.execute(
        "UPDATE students SET full_name = ?, department = ?, semester = ?, email = ? WHERE id = ?",
        (name, department.strip() or "Computer Science", semester.strip() or "Semester 6", email.strip(), student_db_id),
    )
    # Keep student_name in sync on their problems & notifications
    conn.execute("UPDATE problems SET student_name = ? WHERE student_db_id = ?", (name, student_db_id))
    conn.execute(
        "UPDATE faculty_notifications SET student_name = ? WHERE problem_id IN (SELECT id FROM problems WHERE student_db_id = ?)",
        (name, student_db_id),
    )
    conn.commit()
    conn.close()
    return True, "Profile updated successfully!"


def update_problem_by_student(
    problem_id: int,
    student_db_id: int,
    category: str,
    subcategory: str,
    subject: str,
    description: str,
    priority: str,
    emergency_note: str,
    new_photo_filename: str | None = None,
):
    """Allow a student to edit their own submitted problem if they made a mistake."""
    if priority not in ("Normal", "Critical"):
        priority = "Normal"
    em_note = emergency_note.strip() if priority == "Critical" else ""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM problems WHERE id = ? AND student_db_id = ?",
        (problem_id, student_db_id),
    ).fetchone()
    if not row:
        conn.close()
        return False

    photo_to_save = row["photo_filename"]
    if new_photo_filename is not None:
        photo_to_save = new_photo_filename

    conn.execute(
        """
        UPDATE problems
        SET category = ?, subcategory = ?, subject = ?, description = ?,
            priority = ?, emergency_note = ?, photo_filename = ?
        WHERE id = ? AND student_db_id = ?
        """,
        (category, subcategory, subject, description.strip(), priority, em_note, photo_to_save, problem_id, student_db_id),
    )
    # Update any existing faculty notification text if emergency
    conn.execute(
        """
        UPDATE faculty_notifications
        SET category = ?, emergency_note = ?, description = ?
        WHERE problem_id = ?
        """,
        (category, em_note or "Critical emergency problem reported by student.", description.strip()[:220], problem_id),
    )
    # If upgraded from Normal -> Critical and no notification exists yet, send alerts to all faculty
    if priority == "Critical" and row["priority"] != "Critical":
        ts = now_str()
        for f in conn.execute("SELECT id FROM faculty").fetchall():
            conn.execute(
                """
                INSERT INTO faculty_notifications (
                    faculty_id, problem_id, student_id, student_name,
                    category, emergency_note, description, is_read, is_dismissed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, ?)
                """,
                (f["id"], problem_id, row["student_id"], row["student_name"], category, em_note or "Critical emergency problem reported by student.", description.strip()[:220], ts),
            )
    conn.commit()
    conn.close()
    return True


def delete_problem_by_student(problem_id: int, student_db_id: int) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT photo_filename FROM problems WHERE id = ? AND student_db_id = ?",
        (problem_id, student_db_id),
    ).fetchone()
    if not row:
        conn.close()
        return False
    if row["photo_filename"]:
        fpath = config.UPLOADS_DIR / row["photo_filename"]
        if fpath.exists():
            try:
                fpath.unlink()
            except OSError:
                pass
    conn.execute("DELETE FROM problems WHERE id = ? AND student_db_id = ?", (problem_id, student_db_id))
    conn.commit()
    conn.close()
    return True


def get_student_by_id(student_db_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE id = ?", (student_db_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_students():
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.id, s.student_id, s.full_name, s.department, s.semester, s.email,
               s.login_count, s.last_login_at, s.created_at,
               COUNT(p.id) AS total_problems,
               SUM(CASE WHEN p.status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
               SUM(CASE WHEN p.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress_count,
               SUM(CASE WHEN p.status = 'Resolved' THEN 1 ELSE 0 END) AS resolved_count
        FROM students s
        LEFT JOIN problems p ON p.student_db_id = s.id
        GROUP BY s.id
        ORDER BY s.id DESC
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Faculty Auth & Management
# ---------------------------------------------------------------------------

def create_faculty(username: str, full_name: str, password: str, department: str = "Computer Science", email: str = ""):
    uname = username.strip().lower()
    name = " ".join(full_name.strip().split())
    if len(uname) < 3 or len(name) < 2:
        return False, "Username (min 3 chars) and Full Name (min 2 chars) are required."
    ok_pw, pw_msg = validate_strong_password(password)
    if not ok_pw:
        return False, pw_msg
    conn = get_connection()
    if conn.execute("SELECT 1 FROM faculty WHERE username = ?", (uname,)).fetchone():
        conn.close()
        return False, f"Faculty username '{uname}' already exists."
    conn.execute(
        "INSERT INTO faculty (username, full_name, department, email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (uname, name, department.strip() or "Computer Science", email.strip(), generate_password_hash(password), now_str()),
    )
    conn.commit()
    conn.close()
    return True, f"Faculty account '{name}' created."


def verify_faculty(username: str, password: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM faculty WHERE username = ?", (username.strip().lower(),)).fetchone()
    conn.close()
    if row and check_password_hash(row["password_hash"], password):
        return dict(row)
    return None


def get_all_faculty():
    conn = get_connection()
    rows = conn.execute("SELECT id, username, full_name, department, email, created_at FROM faculty ORDER BY id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_faculty(faculty_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM faculty WHERE id = ?", (faculty_id,))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Admin Auth
# ---------------------------------------------------------------------------

def verify_admin(username: str, password: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM admins WHERE username = ?", (username.strip(),)).fetchone()
    conn.close()
    if row and check_password_hash(row["password_hash"], password):
        return dict(row)
    return None


# ---------------------------------------------------------------------------
# Problems CRUD (Strict Student Privacy Scoping)
# ---------------------------------------------------------------------------

def create_problem(
    student_row: dict,
    category: str,
    subcategory: str,
    subject: str,
    description: str,
    photo_filename: str = "",
    priority: str = "Normal",
    emergency_note: str = "",
) -> int:
    if priority not in ("Normal", "Critical"):
        priority = "Normal"
    em_note = emergency_note.strip() if priority == "Critical" else ""
    conn = get_connection()
    ts = now_str()
    cur = conn.execute(
        """
        INSERT INTO problems (
            student_db_id, student_id, student_name,
            category, subcategory, subject, description,
            priority, emergency_note, photo_filename, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """,
        (
            student_row["id"],
            student_row["student_id"],
            student_row["full_name"],
            category,
            subcategory,
            subject,
            description.strip(),
            priority,
            em_note,
            photo_filename,
            ts,
        ),
    )
    pid = cur.lastrowid

    # Auto-dispatch emergency notification to ALL faculty members if Critical
    if priority == "Critical":
        fac_rows = conn.execute("SELECT id FROM faculty").fetchall()
        for f in fac_rows:
            conn.execute(
                """
                INSERT INTO faculty_notifications (
                    faculty_id, problem_id, student_id, student_name,
                    category, emergency_note, description, is_read, is_dismissed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, ?)
                """,
                (
                    f["id"],
                    pid,
                    student_row["student_id"],
                    student_row["full_name"],
                    category,
                    em_note or "Critical emergency problem reported by student.",
                    description.strip()[:220],
                    ts,
                ),
            )

    conn.commit()
    conn.close()
    return pid


def get_problems_for_student(student_db_id: int):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM problems WHERE student_db_id = ? ORDER BY id DESC",
        (student_db_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_problem_for_student(problem_id: int, student_db_id: int):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM problems WHERE id = ? AND student_db_id = ?",
        (problem_id, student_db_id),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_problem_by_photo(photo_filename: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM problems WHERE photo_filename = ?",
        (photo_filename,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_problems(category_filter: str = "", status_filter: str = "", search: str = "", priority_filter: str = "", exclude_hidden_for_faculty: int | None = None):
    conn = get_connection()
    query = "SELECT p.* FROM problems p WHERE 1=1"
    params = []

    if exclude_hidden_for_faculty is not None:
        query += " AND p.id NOT IN (SELECT problem_id FROM faculty_hidden_problems WHERE faculty_id = ?)"
        params.append(exclude_hidden_for_faculty)
    if category_filter:
        query += " AND p.category = ?"
        params.append(category_filter)
    if status_filter:
        query += " AND p.status = ?"
        params.append(status_filter)
    if priority_filter:
        query += " AND p.priority = ?"
        params.append(priority_filter)
    if search:
        like = f"%{search.strip()}%"
        query += " AND (p.student_id LIKE ? OR p.student_name LIKE ? OR p.description LIKE ? OR p.subcategory LIKE ? OR p.subject LIKE ? OR p.emergency_note LIKE ?)"
        params.extend([like, like, like, like, like, like])

    query += " ORDER BY CASE WHEN p.priority = 'Critical' AND p.status != 'Resolved' THEN 0 ELSE 1 END, p.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_faculty_notifications(faculty_id: int, include_dismissed: bool = False):
    conn = get_connection()
    if include_dismissed:
        rows = conn.execute(
            "SELECT * FROM faculty_notifications WHERE faculty_id = ? ORDER BY id DESC LIMIT 50",
            (faculty_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM faculty_notifications WHERE faculty_id = ? AND is_dismissed = 0 ORDER BY id DESC LIMIT 50",
            (faculty_id,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notifications_read(faculty_id: int, notif_id: int | None = None):
    conn = get_connection()
    if notif_id is not None:
        conn.execute(
            "UPDATE faculty_notifications SET is_read = 1 WHERE id = ? AND faculty_id = ?",
            (notif_id, faculty_id),
        )
    else:
        conn.execute(
            "UPDATE faculty_notifications SET is_read = 1 WHERE faculty_id = ? AND is_dismissed = 0",
            (faculty_id,),
        )
    conn.commit()
    conn.close()


def dismiss_faculty_notification(faculty_id: int, notif_id: int | None = None):
    """Quietly clear one or all emergency notifications for this faculty member."""
    conn = get_connection()
    if notif_id is not None:
        conn.execute(
            "UPDATE faculty_notifications SET is_read = 1, is_dismissed = 1 WHERE id = ? AND faculty_id = ?",
            (notif_id, faculty_id),
        )
    else:
        conn.execute(
            "UPDATE faculty_notifications SET is_read = 1, is_dismissed = 1 WHERE faculty_id = ?",
            (faculty_id,),
        )
    conn.commit()
    conn.close()


def hide_problem_for_faculty(faculty_id: int, problem_id: int):
    conn = get_connection()
    conn.execute(
        "INSERT OR IGNORE INTO faculty_hidden_problems (faculty_id, problem_id, hidden_at) VALUES (?, ?, ?)",
        (faculty_id, problem_id, now_str()),
    )
    conn.commit()
    conn.close()


def hide_resolved_for_faculty(faculty_id: int) -> int:
    conn = get_connection()
    rows = conn.execute("SELECT id FROM problems WHERE status = 'Resolved'").fetchall()
    ts = now_str()
    for r in rows:
        conn.execute(
            "INSERT OR IGNORE INTO faculty_hidden_problems (faculty_id, problem_id, hidden_at) VALUES (?, ?, ?)",
            (faculty_id, r["id"], ts),
        )
    conn.commit()
    conn.close()
    return len(rows)


def restore_hidden_for_faculty(faculty_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM faculty_hidden_problems WHERE faculty_id = ?", (faculty_id,))
    conn.commit()
    conn.close()


def count_hidden_for_faculty(faculty_id: int) -> int:
    conn = get_connection()
    cnt = conn.execute(
        "SELECT COUNT(*) FROM faculty_hidden_problems WHERE faculty_id = ?",
        (faculty_id,),
    ).fetchone()[0]
    conn.close()
    return cnt


def update_problem_status(problem_id: int, status: str, response_text: str, responded_by: str):
    if status not in set(config.STATUS_OPTIONS):
        status = "Pending"
    conn = get_connection()
    conn.execute(
        """
        UPDATE problems
        SET status = ?, response_text = ?, responded_by = ?, updated_at = ?
        WHERE id = ?
        """,
        (status, response_text.strip(), responded_by, now_str(), problem_id),
    )
    conn.commit()
    conn.close()


def delete_problem(problem_id: int):
    conn = get_connection()
    row = conn.execute("SELECT photo_filename FROM problems WHERE id = ?", (problem_id,)).fetchone()
    if row and row["photo_filename"]:
        fpath = config.UPLOADS_DIR / row["photo_filename"]
        if fpath.exists():
            try:
                fpath.unlink()
            except OSError:
                pass
    conn.execute("DELETE FROM problems WHERE id = ?", (problem_id,))
    conn.commit()
    conn.close()


def get_dashboard_stats():
    conn = get_connection()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_faculty = conn.execute("SELECT COUNT(*) FROM faculty").fetchone()[0]
    total_problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM problems WHERE status = 'Pending'").fetchone()[0]
    in_progress = conn.execute("SELECT COUNT(*) FROM problems WHERE status = 'In Progress'").fetchone()[0]
    resolved = conn.execute("SELECT COUNT(*) FROM problems WHERE status = 'Resolved'").fetchone()[0]
    education = conn.execute("SELECT COUNT(*) FROM problems WHERE category = 'Education Problems'").fetchone()[0]
    other = conn.execute("SELECT COUNT(*) FROM problems WHERE category = 'Other Activities'").fetchone()[0]
    with_photo = conn.execute("SELECT COUNT(*) FROM problems WHERE photo_filename != ''").fetchone()[0]
    critical_open = conn.execute("SELECT COUNT(*) FROM problems WHERE priority = 'Critical' AND status != 'Resolved'").fetchone()[0]
    conn.close()
    return {
        "total_students": total_students,
        "total_faculty": total_faculty,
        "total_problems": total_problems,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "education": education,
        "other": other,
        "with_photo": with_photo,
        "critical_open": critical_open,
    }
