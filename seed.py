"""Starting data. Run `python seed.py` for lockers, semesters and ONE administrator account.
Run `python seed.py --demo` to also add sample accounts for testing and the live demo.

The administrator password is read from the ADMIN_PASSWORD environment variable (or .env).
Demo accounts use passwords that are printed to the terminal and must never be used in production."""
import os
import sys
import secrets
import mysql.connector
from datetime import date
from werkzeug.security import generate_password_hash
import config

DEMO = "--demo" in sys.argv

db = mysql.connector.connect(**config.DB)
cur = db.cursor()

# Lockers: COECSA floors 2,3,5,6,7,8 x15 | Sotero 2,3,4 x20 | JPL 2,3,4 x20  (= 210)
plan = {"COECSA": ([2, 3, 5, 6, 7, 8], 15), "Sotero": ([2, 3, 4], 20), "JPL": ([2, 3, 4], 20)}
for b, (floors, n) in plan.items():
    for f in floors:
        for i in range(1, n + 1):
            cur.execute("INSERT IGNORE INTO lockers (locker_id, building, floor) VALUES (%s,%s,%s)",
                        (f"{b[:3].upper()}-{f}{i:02d}", b, f))

# Semester dates are placeholders: replace them with the real academic calendar (Settings page).
for sem in [
    ("2026-2027-1", "2026-2027", 1, date(2026, 8, 17), date(2026, 12, 19)),
    ("2026-2027-2", "2026-2027", 2, date(2027, 1, 11), date(2027, 5, 29)),
]:
    cur.execute("""INSERT INTO semesters VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE
                   school_year = VALUES(school_year), term = VALUES(term),
                   date_start = VALUES(date_start), date_end = VALUES(date_end)""", sem)

def add_user(sid, name, email, pw, role):
    cur.execute("INSERT IGNORE INTO users VALUES (%s,%s,%s,%s,%s)",
                (sid, name, email, generate_password_hash(pw), role))

admin_pw = os.environ.get("ADMIN_PASSWORD")
if not admin_pw:
    admin_pw = secrets.token_urlsafe(12) + "#A1"
    print(f"ADMIN_PASSWORD not set. Generated administrator password: {admin_pw}")
add_user("ADM-0001", "Administrator", "admin@lpu.test", admin_pw, "Administrator")

if DEMO:
    demo = [("2025-2-00001", "Sample Student", "student@lpu.test", "Student#123", "Student"),
            ("EMP-0001", "Sample Professor", "prof@lpu.test", "Prof#12345", "Professor/Staff"),
            ("MNT-0001", "Sample Maintenance", "maintenance@lpu.test", "Maint#12345", "Maintenance")]
    for row in demo:
        add_user(*row)
    print("Demo accounts added (testing only):")
    for sid, _, _, pw, role in demo:
        print(f"  {role:16} {sid}  {pw}")
db.commit()
print("Seeded.")
