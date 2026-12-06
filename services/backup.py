"""Object serialization and restore (Activity 3).

create_backup()  reads the database, turns every row into a domain object (Locker, Semester,
                 RentalRequest, Assignment), serializes the objects with to_dict() and writes
                 one JSON file in the backups/ folder.
restore_backup() reads that JSON file, rebuilds the objects with from_dict(), validates them
                 and saves them back to the database in one transaction.
"""
import json
import os
import re
from datetime import datetime
from decimal import Decimal

import mysql.connector

import config
from db import get_db, query
from models import Locker, Semester, RentalRequest, Assignment
from services.rentals import RuleError

BACKUP_VERSION = 1
FILE_PATTERN = re.compile(r"^lockerlog-\d{8}-\d{6}\.json$")

# JSON key -> (class, table, columns the class holds)
KINDS = {
    "semesters":   (Semester, "semesters"),
    "lockers":     (Locker, "lockers"),
    "requests":    (RentalRequest, "rental_requests"),
    "assignments": (Assignment, "assignments"),
}


def _rows_to_objects(cls, table, order):
    cols = ", ".join(f for f in cls.__dataclass_fields__)
    return [cls(**row) for row in query(f"SELECT {cols} FROM {table} ORDER BY {order}")]


def snapshot():
    """Read the whole system state as a dict of serialized objects."""
    data = {
        "semesters":   _rows_to_objects(Semester, "semesters", "date_start"),
        "lockers":     _rows_to_objects(Locker, "lockers", "locker_id"),
        "requests":    _rows_to_objects(RentalRequest, "rental_requests", "request_id"),
        "assignments": _rows_to_objects(Assignment, "assignments", "assignment_id"),
    }
    out = {key: [o.to_dict() for o in objs] for key, objs in data.items()}
    rate = query("SELECT setting_value FROM settings WHERE setting_key='rate_per_day'", one=True)
    out["rate_per_day"] = rate["setting_value"] if rate else "5.00"
    return out


def create_backup():
    """Write a snapshot to backups/lockerlog-YYYYMMDD-HHMMSS.json. Returns (filename, counts)."""
    os.makedirs(config.BACKUP_DIR, exist_ok=True)
    state = snapshot()
    payload = {"app": "LockerLog", "version": BACKUP_VERSION,
               "created_at": datetime.now().isoformat(timespec="seconds"), **state}
    filename = datetime.now().strftime("lockerlog-%Y%m%d-%H%M%S.json")
    try:
        with open(os.path.join(config.BACKUP_DIR, filename), "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except OSError as e:
        raise RuleError(f"Could not write the backup file: {e.strerror}")
    return filename, {k: len(state[k]) for k in KINDS}


def list_backups():
    """Newest first: [{'name', 'size', 'modified'}]."""
    if not os.path.isdir(config.BACKUP_DIR):
        return []
    items = []
    for name in os.listdir(config.BACKUP_DIR):
        if FILE_PATTERN.match(name):
            st = os.stat(os.path.join(config.BACKUP_DIR, name))
            items.append({"name": name, "size": st.st_size,
                          "modified": datetime.fromtimestamp(st.st_mtime)})
    return sorted(items, key=lambda i: i["name"], reverse=True)


def load_backup(filename):
    """Read and validate a backup file. Returns {kind: [objects]} plus the rate."""
    if not FILE_PATTERN.match(filename or ""):
        raise RuleError("Invalid backup file name")
    path = os.path.join(config.BACKUP_DIR, filename)
    try:
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
    except FileNotFoundError:
        raise RuleError("Backup file not found")
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise RuleError("Backup file is damaged and cannot be read")
    if payload.get("app") != "LockerLog" or payload.get("version") != BACKUP_VERSION:
        raise RuleError("This is not a LockerLog backup of the supported version")
    try:
        objects = {key: [cls.from_dict(d) for d in payload[key]] for key, (cls, _) in KINDS.items()}
        objects["rate_per_day"] = Decimal(payload["rate_per_day"])
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise RuleError("Backup file has missing or invalid data")
    return objects


def restore_backup(filename):
    """Rebuild the objects from the file and save them. All or nothing. Returns restored counts."""
    objects = load_backup(filename)
    db = get_db()
    cur = db.cursor()
    counts = {k: 0 for k in KINDS}
    skipped = 0
    try:
        if db.in_transaction:
            db.rollback()
        db.start_transaction()
        for s in objects["semesters"]:
            cur.execute("INSERT INTO semesters (semester_id, school_year, term, date_start, date_end) "
                        "VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE school_year=VALUES(school_year), "
                        "term=VALUES(term), date_start=VALUES(date_start), date_end=VALUES(date_end)",
                        (s.semester_id, s.school_year, s.term, s.date_start, s.date_end))
            counts["semesters"] += 1
        for l in objects["lockers"]:
            cur.execute("INSERT INTO lockers (locker_id, building, floor, status) VALUES (%s,%s,%s,%s) "
                        "ON DUPLICATE KEY UPDATE building=VALUES(building), floor=VALUES(floor), "
                        "status=VALUES(status)", (l.locker_id, l.building, l.floor, l.status))
            counts["lockers"] += 1
        for r in objects["requests"]:
            try:
                cur.execute("INSERT INTO rental_requests (request_id, school_id, locker_id, semester_id, "
                            "date_submitted, status, plan, months) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
                            "ON DUPLICATE KEY UPDATE status=VALUES(status)",
                            (r.request_id, r.school_id, r.locker_id, r.semester_id,
                             r.date_submitted, r.status, r.plan, r.months))
                counts["requests"] += 1
            except mysql.connector.IntegrityError:
                skipped += 1                 # e.g. the account no longer exists
        for a in objects["assignments"]:
            try:
                cur.execute("INSERT INTO assignments (assignment_id, request_id, school_id, locker_id, "
                            "semester_id, date_start, date_end, rate_per_day, total_fee, status, assigned_by) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE "
                            "status=VALUES(status)",
                            (a.assignment_id, a.request_id, a.school_id, a.locker_id, a.semester_id,
                             a.date_start, a.date_end, a.rate_per_day, a.total_fee, a.status, a.assigned_by))
                counts["assignments"] += 1
            except mysql.connector.IntegrityError:
                skipped += 1
        cur.execute("UPDATE settings SET setting_value=%s WHERE setting_key='rate_per_day'",
                    (str(objects["rate_per_day"]),))
        db.commit()
    except mysql.connector.Error as e:
        db.rollback()
        raise RuleError(f"Restore failed and nothing was changed: {e.msg}")
    finally:
        cur.close()
    counts["skipped"] = skipped
    return counts
