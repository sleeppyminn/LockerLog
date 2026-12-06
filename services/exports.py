"""File input/output (Activity 2): CSV export of records, text receipt, CSV import of lockers."""
import csv
import io
import os
from datetime import datetime

import mysql.connector

import config
from db import get_db, query
from services.rentals import RuleError

BUILDINGS = ("COECSA", "Sotero", "JPL")


def _new_path(prefix, ext):
    os.makedirs(config.EXPORT_DIR, exist_ok=True)
    return os.path.join(config.EXPORT_DIR, datetime.now().strftime(f"{prefix}-%Y%m%d-%H%M%S.{ext}"))


def _write_csv(path, header, rows):
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel-friendly
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    except OSError as e:
        raise RuleError(f"Could not write the file: {e.strerror}")
    return path


def export_activity_log():
    rows = query("SELECT logged_at, school_id, action, locker_id, rule_blocked "
                 "FROM activity_log ORDER BY log_id")
    return _write_csv(_new_path("activity-log", "csv"),
                      ["logged_at", "school_id", "action", "locker_id", "rule_blocked"],
                      [[r["logged_at"], r["school_id"] or "", r["action"], r["locker_id"] or "",
                        r["rule_blocked"] or ""] for r in rows])


def export_lockers():
    rows = query("SELECT locker_id, building, floor, status FROM lockers ORDER BY locker_id")
    return _write_csv(_new_path("lockers", "csv"), ["locker_id", "building", "floor", "status"],
                      [[r["locker_id"], r["building"], r["floor"], r["status"]] for r in rows])


def write_receipt(school_id):
    """Plain-text rental summary for a holder's current assignment. Returns the file path."""
    a = query("SELECT a.*, l.building, l.floor, s.school_year, s.term, u.name FROM assignments a "
              "JOIN lockers l ON l.locker_id=a.locker_id JOIN semesters s ON s.semester_id=a.semester_id "
              "JOIN users u ON u.school_id=a.school_id "
              "WHERE a.school_id=%s AND a.status IN ('Active','Expired')", (school_id,), one=True)
    if not a:
        raise RuleError("You have no assigned locker")
    lines = [
        "LOCKERLOG RENTAL SUMMARY",
        "Lyceum of the Philippines University - Cavite",
        "=" * 44,
        f"Name         : {a['name']} ({a['school_id']})",
        f"Locker       : {a['locker_id']} ({a['building']}, floor {a['floor']})",
        f"Semester     : {a['school_year']} - Sem {a['term']}",
        f"Start date   : {a['date_start']}",
        f"Expiry date  : {a['date_end']}",
        f"Rate per day : PHP {a['rate_per_day']}",
        f"Total fee    : PHP {a['total_fee']}",
        f"Status       : {a['status']}",
        "=" * 44,
        "Payment is made at the cashier or office. This summary is not an official receipt.",
    ]
    path = _new_path(f"summary-{school_id}", "txt")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError as e:
        raise RuleError(f"Could not write the file: {e.strerror}")
    return path


def import_lockers(stream):
    """Read a CSV (locker_id, building, floor) and add the lockers that are valid.

    Returns (added, errors). Each bad row is reported with its line number and skipped;
    a bad row never stops the rest of the file."""
    try:
        text = stream.read()
        if isinstance(text, bytes):
            text = text.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise RuleError("The file is not a readable text (CSV) file")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not {"locker_id", "building", "floor"} <= set(reader.fieldnames):
        raise RuleError("CSV must have the columns: locker_id, building, floor")
    db = get_db()
    cur = db.cursor()
    added, errors = 0, []
    try:
        for line_no, row in enumerate(reader, start=2):
            lid = (row["locker_id"] or "").strip()
            building = (row["building"] or "").strip()
            try:
                floor = int((row["floor"] or "").strip())
            except ValueError:
                errors.append(f"Line {line_no}: floor must be a number")
                continue
            if not lid or building not in BUILDINGS:
                errors.append(f"Line {line_no}: needs a locker_id and a building of {', '.join(BUILDINGS)}")
                continue
            try:
                cur.execute("INSERT INTO lockers (locker_id, building, floor) VALUES (%s,%s,%s)",
                            (lid, building, floor))
                added += 1
            except mysql.connector.IntegrityError:
                errors.append(f"Line {line_no}: {lid} already exists")
        db.commit()
    finally:
        cur.close()
    return added, errors
