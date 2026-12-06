from functools import wraps
from flask import Flask, render_template, request, redirect, session, flash, abort, jsonify, g, url_for, send_file
import config
from db import query, close_db, get_db
from models import create_user
from services import rentals, campus as campus_map, backup, exports
from services.rentals import RuleError
from services.fees import get_rate_per_day, compute_assignment, months_available
from datetime import date

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(close_db)

def current_user():
    if "school_id" not in session:
        return None
    row = query("SELECT * FROM users WHERE school_id=%s", (session["school_id"],), one=True)
    return create_user(row) if row else None

def needs(action):
    """Decorator: login + permission check. Polymorphism: user.can(action)."""
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            user = current_user()
            if not user:
                return redirect("/login")
            if not user.can(action):
                rentals.log_action(user.school_id, "access_denied", None, f"Missing permission: {action}")
                abort(403)
            g.user = user
            return f(*a, **kw)
        return wrapper
    return deco

@app.route("/", methods=["GET"])
def index():
    user = current_user()
    return redirect(user.dashboard_route() if user else "/login")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        row = query("SELECT * FROM users WHERE school_id=%s", (request.form["school_id"],), one=True)
        user = create_user(row) if row else None
        # login-blocks.js signs in without reloading so the card can break into the welcome
        wants_json = request.headers.get("X-Requested-With") == "fetch"
        if user and user.verify_password(request.form["password"]):
            session["school_id"] = user.school_id
            if wants_json:
                return jsonify(ok=True, name=user.name, next_url=user.dashboard_route())
            # Show the big "Welcome, <name>" heading (glyph-sand.js), then login.js moves on to next_url
            return render_template("login.html", welcome=user, next_url=user.dashboard_route())
        if wants_json:
            return jsonify(ok=False, error="Incorrect ID number or password"), 401
        flash("Incorrect ID number or password", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------- Campus map (landing page after login) ----------
@app.route("/campus")
@needs("view_availability")
def campus():
    rows = query("SELECT building, status, COUNT(*) AS n FROM lockers GROUP BY building, status")
    return render_template("campus.html", cm=campus_map, stats=campus_map.summarize(rows))

@app.route("/campus/<slug>")
@needs("view_availability")
def campus_building(slug):
    building = campus_map.BUILDINGS.get(slug.lower())
    if not building:
        abort(404)
    rows = query("SELECT * FROM lockers WHERE building=%s ORDER BY floor, locker_id", (building["name"],))
    counts, floors = campus_map.floors_of(rows)
    return render_template("campus_building.html", cm=campus_map, slug=slug.lower(),
                           building=building, counts=counts, floors=floors)

# ---------- Borrower ----------
@app.route("/lockers")
def lockers():
    # The locker list was replaced by the campus map and building pages; keep old links working.
    return redirect("/campus")

@app.route("/request/<locker_id>", methods=["GET", "POST"])
@needs("request_locker")
def request_locker(locker_id):
    sems = query("SELECT * FROM semesters WHERE date_end > CURDATE() ORDER BY date_start")
    # Monthly plan: months run within the current (or next) semester
    current = sems[0] if sems else None
    max_months = months_available(current, date.today()) if current else 0
    if request.method == "POST":
        try:
            plan = request.form.get("plan", "Semester")
            if plan == "Monthly":
                if not current:
                    raise RuleError("No semester is open for renting")
                semester_id, months = current["semester_id"], request.form.get("months", type=int)
            else:
                semester_id, months = request.form.get("semester_id", ""), None
            rentals.submit_request(g.user, locker_id, semester_id, plan, months)
            flash("Request submitted. Wait for the administrator's decision.", "success")
            return redirect("/my-locker")
        except RuleError as e:
            flash(str(e), "error")
    # "Back" returns to the locker's building page (or the campus map if the building is unknown)
    loc = query("SELECT building FROM lockers WHERE locker_id=%s", (locker_id,), one=True)
    slug = campus_map.slug_for(loc["building"]) if loc else None
    back_url = url_for("campus_building", slug=slug) if slug else url_for("campus")
    return render_template("request_form.html", locker_id=locker_id, semesters=sems,
                           current=current, max_months=max_months,
                           rate=get_rate_per_day(), back_url=back_url)

@app.route("/api/fee")                      # fee preview (prorated from today)
@needs("request_locker")
def fee_preview():
    sem = query("SELECT * FROM semesters WHERE semester_id=%s", (request.args.get("semester_id"),), one=True)
    months = request.args.get("months", type=int) if request.args.get("plan") == "Monthly" else None
    try:
        start, end, days, fee = compute_assignment(sem, date.today(), get_rate_per_day(), months)
        return jsonify(start=str(start), end=str(end), days=days, fee=str(fee))
    except (ValueError, TypeError):
        return jsonify(error="Semester has already ended"), 400

@app.route("/my-locker")
@needs("view_own_locker")
def my_locker():
    uid = g.user.school_id
    asg = query("SELECT a.*, s.school_year, s.term, l.building, l.floor, r.plan, r.months FROM assignments a "
                "JOIN rental_requests r ON r.request_id=a.request_id "
                "JOIN semesters s ON s.semester_id=a.semester_id "
                "JOIN lockers l ON l.locker_id=a.locker_id "
                "WHERE a.school_id=%s AND a.status IN ('Active','Expired')", (uid,), one=True)
    pending = query("SELECT r.*, s.school_year, s.term, l.building, l.floor FROM rental_requests r "
                    "JOIN semesters s ON s.semester_id=r.semester_id "
                    "JOIN lockers l ON l.locker_id=r.locker_id "
                    "WHERE r.school_id=%s AND r.status='Pending'", (uid,), one=True)
    return render_template("my_locker.html", asg=asg, pending=pending, user=g.user)

@app.route("/cancel/<request_id>", methods=["POST"])
@needs("cancel_request")
def cancel(request_id):
    try: rentals.cancel_request(g.user, request_id); flash("Request cancelled.", "success")
    except RuleError as e: flash(str(e), "error")
    return redirect("/my-locker")

# ---------- Administrator ----------
@app.route("/admin")
@needs("view_usage")
def admin_dashboard():
    rentals.expire_assignments()
    usage = query("SELECT status, COUNT(*) AS n FROM lockers GROUP BY status")
    pending = query("SELECT r.*, DATEDIFF(CURDATE(), r.date_submitted) AS days_waiting "
                    "FROM rental_requests r WHERE status='Pending' ORDER BY date_submitted")
    log = query("SELECT * FROM activity_log ORDER BY logged_at DESC LIMIT 20")
    return render_template("admin/dashboard.html", usage=usage, pending=pending, log=log)

@app.route("/admin/requests")
@needs("review_requests")
def admin_requests():
    rows = query("SELECT r.*, u.name, s.school_year, s.term, DATEDIFF(CURDATE(), r.date_submitted) AS days_waiting "
                 "FROM rental_requests r JOIN users u USING (school_id) JOIN semesters s USING (semester_id) "
                 "WHERE r.status='Pending' ORDER BY r.date_submitted")
    return render_template("admin/requests.html", requests=rows)    # flag days_waiting > 3

@app.route("/admin/requests/<request_id>/<decision>", methods=["POST"])
@needs("review_requests")
def admin_decide(request_id, decision):
    try:
        if decision == "approve": rentals.approve_request(g.user, request_id)
        elif decision == "reject": rentals.reject_request(g.user, request_id)
        else: abort(404)
        flash(f"Request {decision}d.", "success")
    except RuleError as e:
        flash(str(e), "error")
    return redirect("/admin/requests")

@app.route("/admin/release/<assignment_id>", methods=["POST"])
@needs("release_locker")
def admin_release(assignment_id):
    try: rentals.release_assignment(g.user, assignment_id); flash("Locker released.", "success")
    except RuleError as e: flash(str(e), "error")
    back = request.form.get("back", "")
    return redirect(back if back.startswith("/admin/lockers") else "/admin/lockers")

@app.route("/admin/settings", methods=["GET", "POST"])
@needs("manage_lockers")
def admin_settings():
    db = get_db()
    if request.method == "POST":
        cur = db.cursor()
        if request.form.get("rate_per_day"):
            cur.execute("UPDATE settings SET setting_value=%s WHERE setting_key='rate_per_day'",
                        (request.form["rate_per_day"],))
        if request.form.get("semester_id"):          # add or update a semester
            cur.execute("REPLACE INTO semesters (semester_id, school_year, term, date_start, date_end) "
                        "VALUES (%s,%s,%s,%s,%s)",
                        (request.form["semester_id"], request.form["school_year"], request.form["term"],
                         request.form["date_start"], request.form["date_end"]))
        db.commit(); cur.close()
        rentals.log_action(g.user.school_id, "settings_changed")
        flash("Saved.", "success")
    return render_template("admin/settings.html", rate=get_rate_per_day(),
                           semesters=query("SELECT * FROM semesters ORDER BY date_start"))

# ---------- Administrator: lockers and log ----------
@app.route("/admin/lockers", methods=["GET", "POST"])
@needs("manage_lockers")
def admin_lockers():
    """One building at a time, drawn as cabinets; clicking a door opens its actions panel."""
    import mysql.connector
    rentals.expire_assignments()
    names = [campus_map.BUILDINGS[slug]["name"] for slug in campus_map.CARD_ORDER]
    current = request.args.get("building")
    if current not in names:
        current = names[0]
    if request.method == "POST":
        action, lid = request.form["action"], request.form["locker_id"].strip()
        # after add / edit, show the building the locker is now in
        target = request.form.get("building") if request.form.get("building") in names else current
        back = url_for("admin_lockers", building=target)
        if action == "status":                       # Under Maintenance <-> Available
            try:
                rentals.set_maintenance_status(g.user, lid, request.form["status"])
                flash(f"{lid} is now {request.form['status']}.", "success")
            except RuleError as e:
                flash(str(e), "error")
            return redirect(back)
        db = get_db()
        cur = db.cursor()
        try:
            if action == "add":
                cur.execute("INSERT INTO lockers (locker_id, building, floor) VALUES (%s,%s,%s)",
                            (lid, request.form["building"], request.form["floor"]))
            elif action == "edit":
                cur.execute("UPDATE lockers SET building=%s, floor=%s WHERE locker_id=%s",
                            (request.form["building"], request.form["floor"], lid))
            elif action == "delete":
                cur.execute("DELETE FROM lockers WHERE locker_id=%s AND status='Available'", (lid,))
                if cur.rowcount == 0:
                    raise RuleError("Only an Available locker can be removed")
            else:
                abort(400)
            db.commit()
            rentals.log_action(g.user.school_id, f"locker_{action}", lid if action != "delete" else None)
            done = {"add": "added", "edit": "updated", "delete": "removed"}[action]
            flash(f"Locker {lid} {done}.", "success")
        except mysql.connector.IntegrityError:
            db.rollback()
            flash("Cannot save: duplicate locker ID, or the locker already has history.", "error")
        except RuleError as e:
            db.rollback()
            flash(str(e), "error")
        finally:
            cur.close()
        return redirect(back)
    rows = query("SELECT l.*, a.assignment_id, a.school_id AS holder, u.name AS holder_name, a.date_end "
                 "FROM lockers l LEFT JOIN assignments a ON a.locker_id=l.locker_id "
                 "AND a.status IN ('Active','Expired') LEFT JOIN users u ON u.school_id=a.school_id "
                 "WHERE l.building=%s ORDER BY l.floor, l.locker_id", (current,))
    counts, floors = campus_map.floors_of(rows)
    totals = {r["building"]: r["n"] for r in query("SELECT building, COUNT(*) AS n FROM lockers GROUP BY building")}
    return render_template("admin/lockers.html", buildings=names, current=current, totals=totals,
                           counts=counts, floors=floors, groups=campus_map.GROUPS)


@app.route("/admin/log")
@needs("view_activity_log")
def admin_log():
    rows = query("SELECT * FROM activity_log ORDER BY logged_at DESC LIMIT 200")
    return render_template("admin/log.html", log=rows)


# ---------- Maintenance staff ----------
@app.route("/maintenance", methods=["GET", "POST"])
@needs("set_maintenance_status")
def maintenance():
    """Filtered locker list. Maintenance staff find Expired lockers and switch an unassigned
    locker between Available and Under Maintenance. Blocked changes are written to the log."""
    if request.method == "POST":
        lid, status = request.form["locker_id"], request.form["status"]
        try:
            rentals.set_maintenance_status(g.user, lid, status)
            flash(f"{lid} is now {status}.", "success")
        except RuleError as e:
            flash(str(e), "error")
        return redirect(request.form.get("back") if (request.form.get("back") or "").startswith("/maintenance")
                        else "/maintenance")
    f_status = request.args.get("status", "")
    f_building = request.args.get("building", "")
    f_floor = request.args.get("floor", type=int)
    sql, params = "SELECT * FROM lockers WHERE 1=1", []
    if f_status:
        sql += " AND status=%s"; params.append(f_status)
    if f_building:
        sql += " AND building=%s"; params.append(f_building)
    if f_floor is not None:
        sql += " AND floor=%s"; params.append(f_floor)
    rows = query(sql + " ORDER BY building, floor, locker_id", params)
    counts = {r["status"]: r["n"] for r in query("SELECT status, COUNT(*) AS n FROM lockers GROUP BY status")}
    floors = [r["floor"] for r in query("SELECT DISTINCT floor FROM lockers ORDER BY floor")]
    return render_template("maintenance.html", lockers=rows, counts=counts, floors=floors,
                           f_status=f_status, f_building=f_building, f_floor=f_floor,
                           buildings=[campus_map.BUILDINGS[s]["name"] for s in campus_map.CARD_ORDER],
                           statuses=["Available", "Reserved", "Assigned", "Expired", "Under Maintenance"],
                           back=request.full_path.rstrip("?"))


# ---------- Borrower: own assignment, receipt file ----------
@app.route("/assignment/<assignment_id>")
@needs("view_own_locker")
def assignment_detail(assignment_id):
    """Business Rule 1: a borrower may open only their own assignment."""
    owner = query("SELECT school_id FROM assignments WHERE assignment_id=%s", (assignment_id,), one=True)
    if not owner or owner["school_id"] != g.user.school_id:
        rentals.log_action(g.user.school_id, "access_denied", None, "Tried to open another user's assignment")
        abort(403)
    return redirect("/my-locker")


@app.route("/my-locker/summary.txt")
@needs("view_own_locker")
def my_locker_summary():
    try:
        path = exports.write_receipt(g.user.school_id)
    except RuleError as e:
        flash(str(e), "error")
        return redirect("/my-locker")
    return send_file(path, as_attachment=True, download_name="locker-summary.txt")


# ---------- Administrator: files, backup and restore ----------
@app.route("/admin/data")
@needs("export_data")
def admin_data():
    return render_template("admin/data.html", backups=backup.list_backups())


@app.route("/admin/export/<what>")
@needs("export_data")
def admin_export(what):
    try:
        if what == "log":
            path = exports.export_activity_log()
        elif what == "lockers":
            path = exports.export_lockers()
        else:
            abort(404)
    except RuleError as e:
        flash(str(e), "error")
        return redirect("/admin/data")
    rentals.log_action(g.user.school_id, f"export_{what}")
    return send_file(path, as_attachment=True)


@app.route("/admin/import-lockers", methods=["POST"])
@needs("manage_lockers")
def admin_import_lockers():
    file = request.files.get("file")
    try:
        if not file or not file.filename.lower().endswith(".csv"):
            raise RuleError("Choose a .csv file")
        added, errors = exports.import_lockers(file.stream)
        rentals.log_action(g.user.school_id, "lockers_imported", None, f"{added} added, {len(errors)} skipped")
        flash(f"Import finished: {added} locker(s) added, {len(errors)} row(s) skipped.", "success")
        for err in errors[:5]:
            flash(err, "error")
    except RuleError as e:
        flash(str(e), "error")
    return redirect("/admin/data")


@app.route("/admin/backup", methods=["POST"])
@needs("manage_backups")
def admin_backup():
    try:
        name, counts = backup.create_backup()
        rentals.log_action(g.user.school_id, "backup_created")
        flash(f"Backup saved as {name}: " + ", ".join(f"{n} {k}" for k, n in counts.items()) + ".", "success")
    except RuleError as e:
        flash(str(e), "error")
    return redirect("/admin/data")


@app.route("/admin/restore", methods=["POST"])
@needs("manage_backups")
def admin_restore():
    name = request.form.get("file", "")
    try:
        counts = backup.restore_backup(name)
        rentals.log_action(g.user.school_id, "backup_restored", None, name)
        flash(f"Restored {counts['lockers']} lockers, {counts['semesters']} semesters, "
              f"{counts['requests']} requests and {counts['assignments']} assignments"
              + (f" ({counts['skipped']} skipped)." if counts["skipped"] else "."), "success")
    except RuleError as e:
        rentals.log_action(g.user.school_id, "restore_blocked", None, str(e))
        flash(str(e), "error")
    return redirect("/admin/data")


@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403


@app.context_processor
def inject_user():
    return {"me": current_user()}


if __name__ == "__main__":
    app.run(debug=config.DEBUG)
