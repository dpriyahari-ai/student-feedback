# VoiceBox — Student Problem Management System

A clean, modern, responsive **Student Problem Management System** built with **Flask, SQLite, HTML, CSS, and JavaScript** featuring **Student** and **Faculty** portals.

## Features
- **Student Portal (`/student`)**
  - One-time registration with **Unique Student ID + Unique Student Name**.
  - **Strong Password Policy** (8+ chars, uppercase, lowercase, number, special char). Passwords are hashed and never displayed anywhere.
  - Login with **Student Name + Student ID + Password** (same account reopens on every login).
  - Submit problems in two categories: **Education Problems** & **Other Activities** (with live photo upload preview).
  - Mark urgent issues as **Critical / Emergency** with an **Emergency Note** sent automatically to Faculty.
  - Edit Profile and Edit/Delete own submitted problems if there are any mistakes.
  - Strict privacy: students can only view their own problems and photos (`403` on cross-student access).

- **Faculty Portal (`/faculty`)**
  - Separate Faculty Login & Registration (with strong 8+ char password policy).
  - Real-time **Emergency Notification Bell**, floating alert banner, chime, and optional browser desktop alerts (polls every 5 seconds without reloading the page).
  - Quietly clear/dismiss individual alerts, **Clear All** alerts, hide resolved/handled problem cards from Faculty view, and **Restore All** anytime (without deleting Student records).
  - View Education & Other Activities problems, enlarge uploaded photos, update status (`Pending`, `In Progress`, `Resolved`), respond to students, view Registered Students (`/faculty/students`), and export CSV reports.

## How to Run
Double-click `run.bat`, OR run:
```powershell
pip install -r requirements.txt
python app.py
```
Then open **http://127.0.0.1:5000** in your browser.
