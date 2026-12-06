"""End-to-end tests with a real MySQL database (Flask test client).

Safe by design: they only run when LOCKERLOG_TEST_DB=1 and DB_NAME ends with _test, and they
rebuild that database from schema.sql first.   Example (PowerShell):
    $env:LOCKERLOG_TEST_DB='1'; $env:DB_NAME='lockerlog_test'; python -m pytest tests -v
"""
import os
import subprocess
import sys
import mysql.connector
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENABLED = os.environ.get("LOCKERLOG_TEST_DB") == "1" and os.environ.get("DB_NAME", "").endswith("_test")
pytestmark = pytest.mark.skipif(not ENABLED, reason="set LOCKERLOG_TEST_DB=1 and DB_NAME=lockerlog_test")


@pytest.fixture(scope="module")
def app_module():
    name = os.environ["DB_NAME"]
    import config
    cx = mysql.connector.connect(host=config.DB_HOST, user=config.DB_USER, password=config.DB["password"])
    cur = cx.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {name}")
    for stmt in open(os.path.join(ROOT, "schema.sql"), encoding="utf-8").read().replace("lockerlog", name).split(";"):
        if stmt.strip():
            cur.execute(stmt)
    cx.commit(); cx.close()
    env = dict(os.environ, ADMIN_PASSWORD="Test#Admin123")
    subprocess.run([sys.executable, "seed.py", "--demo"], cwd=ROOT, env=env, check=True, capture_output=True)
    import app as app_module
    app_module.app.config["TESTING"] = True
    return app_module


def client_for(app_module, school_id, password):
    c = app_module.app.test_client()
    r = c.post("/login", data={"school_id": school_id, "password": password},
               headers={"X-Requested-With": "fetch"})
    assert r.status_code == 200
    return c


def log_actions(app_module):
    with app_module.app.app_context():
        return [(r["action"], r["rule_blocked"]) for r in app_module.query("SELECT * FROM activity_log")]


def test_wrong_password_is_rejected(app_module):
    c = app_module.app.test_client()
    r = c.post("/login", data={"school_id": "ADM-0001", "password": "nope"}, headers={"X-Requested-With": "fetch"})
    assert r.status_code == 401 and b"Incorrect ID number or password" in r.data


def test_full_rental_workflow(app_module):
    student = client_for(app_module, "2025-2-00001", "Student#123")
    admin = client_for(app_module, "ADM-0001", "Test#Admin123")
    r = student.post("/request/COE-201", data={"plan": "Semester", "semester_id": "2026-2027-1"})
    assert r.status_code == 302
    # rejected invalid action: a second request by the same user, and the same locker by another user
    student.post("/request/COE-202", data={"plan": "Semester", "semester_id": "2026-2027-1"})
    prof = client_for(app_module, "EMP-0001", "Prof#12345")
    prof.post("/request/COE-201", data={"plan": "Semester", "semester_id": "2026-2027-1"})
    actions = log_actions(app_module)
    assert ("request_blocked", "You already have a pending request") in actions
    assert ("request_blocked", "Only an Available locker can be requested") in actions
    with app_module.app.app_context():
        req = app_module.query("SELECT request_id FROM rental_requests WHERE status='Pending'", one=True)
    admin.post(f"/admin/requests/{req['request_id']}/approve")
    page = student.get("/my-locker")
    assert b"COE-201" in page.data and b"Download summary" in page.data
    assert b"LOCKERLOG RENTAL SUMMARY" in student.get("/my-locker/summary.txt").data


def test_role_permissions_are_enforced(app_module):
    student = client_for(app_module, "2025-2-00001", "Student#123")
    maint = client_for(app_module, "MNT-0001", "Maint#12345")
    assert student.get("/admin").status_code == 403
    assert student.get("/maintenance").status_code == 403
    assert maint.get("/admin").status_code == 403
    assert maint.get("/maintenance").status_code == 200
    assert ("access_denied", "Missing permission: view_usage") in log_actions(app_module)


def test_maintenance_rules(app_module):
    maint = client_for(app_module, "MNT-0001", "Maint#12345")
    maint.post("/maintenance", data={"locker_id": "COE-203", "status": "Under Maintenance"})
    with app_module.app.app_context():
        assert app_module.query("SELECT status FROM lockers WHERE locker_id='COE-203'", one=True)["status"] == "Under Maintenance"
    maint.post("/maintenance", data={"locker_id": "COE-201", "status": "Under Maintenance"})   # Assigned
    assert ("maintenance_blocked", "Locker is Reserved/Assigned/Expired") in log_actions(app_module)


def test_another_users_assignment_is_denied(app_module):
    prof = client_for(app_module, "EMP-0001", "Prof#12345")
    with app_module.app.app_context():
        asg = app_module.query("SELECT assignment_id FROM assignments", one=True)["assignment_id"]
    assert prof.get(f"/assignment/{asg}").status_code == 403


def test_backup_and_restore_objects(app_module):
    admin = client_for(app_module, "ADM-0001", "Test#Admin123")
    admin.post("/admin/backup")
    from services import backup
    files = backup.list_backups()
    assert files
    with app_module.app.app_context():
        db = app_module.get_db(); cur = db.cursor()
        cur.execute("UPDATE lockers SET status='Available' WHERE locker_id='COE-201'")
        cur.execute("UPDATE assignments SET status='Released'")
        db.commit()
    r = admin.post("/admin/restore", data={"file": files[0]["name"]}, follow_redirects=True)
    assert b"Restored 210 lockers" in r.data
    with app_module.app.app_context():
        assert app_module.query("SELECT status FROM lockers WHERE locker_id='COE-201'", one=True)["status"] == "Assigned"
        assert app_module.query("SELECT status FROM assignments", one=True)["status"] == "Active"


def test_restore_rejects_bad_files(app_module):
    admin = client_for(app_module, "ADM-0001", "Test#Admin123")
    assert b"Invalid backup file name" in admin.post("/admin/restore", data={"file": "../../etc/passwd"}, follow_redirects=True).data
    import config
    bad = os.path.join(config.BACKUP_DIR, "lockerlog-20000101-000000.json")
    with open(bad, "w") as f:
        f.write("{not json")
    try:
        assert b"damaged" in admin.post("/admin/restore", data={"file": os.path.basename(bad)}, follow_redirects=True).data
    finally:
        os.remove(bad)


def test_csv_export_and_import(app_module):
    admin = client_for(app_module, "ADM-0001", "Test#Admin123")
    r = admin.get("/admin/export/log")
    assert r.status_code == 200 and b"request_blocked" in r.data
    import io
    csv_bytes = b"locker_id,building,floor\nJPL-901,JPL,9\nJPL-902,JPL,abc\nCOE-201,COECSA,2\nBAD-1,Gym,1\n"
    r = admin.post("/admin/import-lockers", data={"file": (io.BytesIO(csv_bytes), "new.csv")},
                   content_type="multipart/form-data", follow_redirects=True)
    assert b"1 locker(s) added, 3 row(s) skipped" in r.data
    r = admin.post("/admin/import-lockers", data={"file": (io.BytesIO(b"a,b\n1,2\n"), "x.csv")},
                   content_type="multipart/form-data", follow_redirects=True)
    assert b"CSV must have the columns" in r.data
