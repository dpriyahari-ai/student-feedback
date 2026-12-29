import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "problem_mgmt.db"

for _d in (DATA_DIR, UPLOADS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

SECRET_KEY = os.environ.get("SPMS_SECRET_KEY", "spms-unique-secret-key-2026-secure")
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB photo upload limit
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

# Problem Categories & Education Sub-Categories
MAIN_CATEGORIES = ["Education Problems", "Other Activities"]

EDUCATION_SUBCATEGORIES = [
    "Subject-related difficulties",
    "Understanding concepts",
    "Assignment problems",
    "Exam-related problems",
    "Faculty-related academic doubts",
]

STATUS_OPTIONS = ["Pending", "In Progress", "Resolved"]

DEPARTMENTS = [
    "Computer Science",
    "AI & Machine Learning",
    "Data Science",
    "Electronics & Comm.",
    "Information Technology",
    "Mechanical Engineering",
    "Civil Engineering",
]

SEMESTERS = [
    "Semester 1",
    "Semester 2",
    "Semester 3",
    "Semester 4",
    "Semester 5",
    "Semester 6",
    "Semester 7",
    "Semester 8",
]

SUBJECTS = [
    "Data Structures & Algorithms",
    "Machine Learning",
    "Database Management Systems",
    "Operating Systems",
    "Computer Networks",
    "Web Technologies",
    "Artificial Intelligence",
    "Discrete Mathematics",
    "Other Subject",
]
