"""Seed demo students, faculty, and realistic Education + Other Activities problems (with sample photos)."""

import config
import database

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except Exception:
    HAS_PIL = False


def _create_sample_photo(filename: str, title: str, subtitle: str, accent: tuple[int, int, int]):
    path = config.UPLOADS_DIR / filename
    if path.exists() or not HAS_PIL:
        return filename if path.exists() else ""

    img = Image.new("RGB", (720, 420), (241, 245, 249))
    draw = ImageDraw.Draw(img)

    # Top accent banner
    draw.rectangle([0, 0, 720, 72], fill=accent)
    draw.text((28, 26), "CAMPUS ISSUE PHOTO  |  STUDENT UPLOAD", fill=(255, 255, 255))

    # Card frame
    draw.rounded_rectangle([36, 102, 684, 384], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)

    # Simple clean illustration boxes
    draw.rounded_rectangle([68, 134, 240, 290], radius=12, fill=(226, 232, 240))
    draw.rectangle([92, 162, 216, 234], fill=accent)
    draw.line([(92, 254), (195, 254)], fill=(100, 116, 139), width=4)
    draw.line([(92, 268), (170, 268)], fill=(148, 163, 184), width=4)

    # Issue labels
    draw.text((272, 162), title, fill=(15, 23, 42))
    draw.text((272, 198), subtitle, fill=(71, 85, 105))
    draw.rounded_rectangle([272, 244, 468, 278], radius=8, fill=(254, 243, 199), outline=(245, 158, 11), width=1)
    draw.text((288, 255), "Sample Attachment Preview", fill=(146, 64, 14))
    draw.text((68, 336), "Uploaded securely via Student Problem Management System", fill=(100, 116, 139))

    img.save(path, "PNG")
    return filename


def seed_all():
    # Seed demo Faculty accounts (strong passwords — hashed in DB, never shown in UI)
    if not database.get_all_faculty():
        database.create_faculty("faculty", "Dr. Lakshmi Narayana", "Faculty@2026", "Computer Science", "lakshmi@college.edu")
        database.create_faculty("faculty2", "Prof. Anitha Reddy", "Faculty#2026", "AI & Machine Learning", "anitha@college.edu")

    # Seed demo Students & Problems only once
    if database.get_all_students():
        return

    demo_students = [
        ("CS2024001", "Aarav Sharma", "Aarav@2026", "Computer Science", "Semester 6", "aarav@college.edu"),
        ("CS2024002", "Priya Reddy", "Priya@2026", "AI & Machine Learning", "Semester 6", "priya@college.edu"),
        ("CS2024003", "Rohan Verma", "Rohan@2026", "Computer Science", "Semester 4", "rohan@college.edu"),
    ]
    created = {}
    for sid, name, pwd, dept, sem, email in demo_students:
        ok, _, row = database.register_student(sid, name, pwd, dept, sem, email)
        if ok and row:
            created[sid] = row

    photo1 = _create_sample_photo("demo_projector_lab3.png", "Lab 3 — Projector Display Fault", "Screen flickers during practical sessions.", (79, 70, 229))
    photo2 = _create_sample_photo("demo_water_cooler.png", "Block B — Drinking Water Cooler", "Water purifier needs filter service on 2nd floor.", (6, 182, 212))

    # 1. Education Problem (Aarav)
    pid1 = database.create_problem(
        created["CS2024001"],
        category="Education Problems",
        subcategory="Understanding concepts",
        subject="Operating Systems",
        description="Difficulty understanding Banker's algorithm and deadlock recovery steps. Requesting one extra revision class with worked examples.",
        photo_filename="",
    )
    database.update_problem_status(pid1, "In Progress", "Extra tutorial scheduled for Friday 3:00 PM in Room 204.", "Dr. Lakshmi Narayana (Faculty)")

    # 2. Other Activities with photo (Aarav)
    database.create_problem(
        created["CS2024001"],
        category="Other Activities",
        subcategory="Campus / Activity",
        subject="",
        description="The projector in Computer Lab 3 keeps flickering and turning off during afternoon sessions.",
        photo_filename=photo1,
    )

    # 3. Education Problem (Priya)
    pid3 = database.create_problem(
        created["CS2024002"],
        category="Education Problems",
        subcategory="Assignment problems",
        subject="Database Management Systems",
        description="Need clarification on the BCNF normalization questions in Assignment 3 before Friday's deadline.",
        photo_filename="",
    )
    database.update_problem_status(pid3, "Resolved", "Solved examples uploaded to the department portal.", "Prof. Anitha Reddy (Faculty)")

    # 4. Education Problem (Priya)
    database.create_problem(
        created["CS2024002"],
        category="Education Problems",
        subcategory="Exam-related problems",
        subject="Machine Learning",
        description="Two mid-semester exams are scheduled on the same day. Requesting a slight timetable review.",
        photo_filename="",
    )

    # 5. Other Activities with photo (Rohan) — stays Pending by default
    database.create_problem(
        created["CS2024003"],
        category="Other Activities",
        subcategory="Campus / Activity",
        subject="",
        description="Drinking water cooler on the 2nd floor of Block B is not cooling properly and needs servicing.",
        photo_filename=photo2,
    )
