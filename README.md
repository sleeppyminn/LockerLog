# LockerLog: Locker Rental and Tracking System

LockerLog is a web application that manages the renting of school lockers. A student picks a locker on an illustrated campus map and submits a rental request. An administrator reviews the request and approves or rejects it. The system calculates the fee, keeps track of who holds which locker, and records every action in an activity log.

**Built with:** Python (Flask), Jinja2, MySQL 8.0.16 or newer, HTML, Tailwind CSS, JavaScript
**Version date:** October 2026

---

## Table of Contents

1. [What the System Does](#what-the-system-does)
2. [How It Works](#how-it-works)
3. [Technology Overview](#technology-overview)
4. [Requirements](#requirements)
5. [Installation](#installation)
6. [Sample Accounts](#sample-accounts)
7. [Quick Demo](#quick-demo)
8. [Using a MySQL Password](#using-a-mysql-password)
9. [Using the Application](#using-the-application)
10. [Business Rules](#business-rules)
11. [Fee Computation](#fee-computation)
12. [Database Design](#database-design)
13. [Project Structure](#project-structure)
14. [Troubleshooting](#troubleshooting)
15. [Notes and Assumptions](#notes-and-assumptions)

---

## What the System Does

LockerLog replaces paper forms and manual lists for locker rentals. It has four kinds of accounts: Student, Professor/Staff, Maintenance and Administrator.

**Student (renter)**
- Browses lockers on an illustrated campus map, one building at a time.
- Submits a rental request for an available locker, for a whole semester or for a number of months.
- Sees a fee preview before submitting.
- Views the current request or locker on the My Locker page and can cancel a pending request.

**Professor/Staff** use the same borrower pages as students.

**Maintenance**
- Opens the Maintenance list, filters lockers by status, building and floor, finds Expired lockers to report, and switches an unassigned locker between Available and Under Maintenance. Blocked changes are recorded in the activity log.

**Administrator**
- Sees a dashboard with locker usage and the requests that are waiting.
- Approves or rejects requests.
- Releases a locker when a renter is finished with it.
- Adds, edits, removes, or marks lockers as under maintenance, directly on the cabinet drawing.
- Changes the daily rate and manages the semester dates.
- Reads the activity log, which lists every action and every action that was blocked.

**Coverage:** three buildings (COECSA, Sotero, and JPL) with 210 lockers in total.

**Files and backup (Administrator)**
- Exports the activity log and the locker list to CSV files (file output).
- Imports lockers from a CSV file; bad rows are skipped and reported (file input).
- Creates a JSON backup of all lockers, semesters, requests and assignments (object serialization) and restores it later (objects rebuilt and saved in one transaction).
- Borrowers can download a text summary of their rental.

**Other features**
- Night mode, which can be switched on the login page, in the renter menu, and in the administrator settings.
- Color-blind mode, which shows locker status in blue and orange instead of green and red. Status icons are always shown as well.
- Business rules are enforced inside the database, so they hold even if the application code has a mistake.

---

## How It Works

The life of one locker rental looks like this:

1. A student opens the campus map and chooses a building.
2. The student clicks an available locker and submits a request. The locker becomes **Reserved** so nobody else can request it.
3. The request appears on the administrator's dashboard as **Pending**.
4. The administrator approves it. The system creates an assignment, sets the start and end dates, calculates the fee, and the locker becomes **Assigned**. If the administrator rejects it, or the student cancels it, the locker goes back to **Available**.
5. When the end date passes, the assignment and the locker become **Expired**. The administrator can then release the locker, which makes it **Available** again.

### Locker statuses

| Status | Meaning |
|---|---|
| Available | Free to be requested |
| Reserved | A pending request exists for it |
| Assigned | Currently rented by a student |
| Expired | The rental period ended and the locker has not been released yet |
| Under Maintenance | Not rentable until an administrator marks it Available again |

---

## Technology Overview

| Layer | Technology | Role |
|---|---|---|
| Backend | Python 3 with Flask | Routes, login, role checks |
| Domain classes | Python (abc, dataclasses) | User hierarchy, Factory, Strategy, serializable records |
| Templates | Jinja2 | Builds the HTML pages on the server |
| Database | MySQL 8.0.16 or newer | Stores all data and enforces the business rules |
| Styling | Tailwind CSS (Play CDN) and custom CSS | Page layout and the Christmas theme, including night mode |
| Frontend scripts | Plain JavaScript | Campus map, block animations, snow effect, fee preview, theme switching |

The first MySQL version to support CHECK constraints is 8.0.16, so older versions will not work.

---

## Requirements

| Software | Version | Download |
|---|---|---|
| Python | 3.10 or newer | https://www.python.org (tick "Add Python to PATH" when installing) |
| MySQL Server | 8.0.16 or newer | https://dev.mysql.com/downloads/installer/ |
| Visual Studio Code | Any recent version | https://code.visualstudio.com |
| Internet connection | Required | Tailwind CSS and the Google Fonts are loaded from the internet |

This guide assumes MySQL runs on the same computer with the `root` user and no password. If your MySQL has a password, see [Using a MySQL Password](#using-a-mysql-password).

---

## Installation

Run every step in the VS Code terminal, in order. The commands are written for Windows PowerShell.

**Step 1. Open the project in VS Code**

Go to **File, Open Folder** and select the project folder (the one that contains `app.py`). Then open a terminal with **Terminal, New Terminal** (shortcut: `` Ctrl + ` ``). The terminal opens inside the project folder, so no `cd` command is needed.

If the terminal shows a shell other than PowerShell, click the dropdown next to the **+** button in the terminal panel and choose **PowerShell**.

**Step 2. Install the dependencies**

```powershell
pip install -r requirements.txt
```

This installs Flask and the MySQL connector.

**Step 3. Create the database**

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -e "source schema.sql"
```

This creates a database named `lockerlog` with all of its tables. If MySQL is installed in a different folder, change the path to match.

**Step 4. Create your settings file**

Copy `.env.example` to `.env` and fill it in (`SECRET_KEY`, `DB_PASSWORD`, `ADMIN_PASSWORD`). The `.env` file is git-ignored. No password or secret key is stored in the source code.

**Step 4b. Load the starting data**

```powershell
python seed.py          # lockers, semesters and one administrator (password from ADMIN_PASSWORD)
python seed.py --demo   # also adds Student, Professor/Staff and Maintenance test accounts
```

The terminal should print `Seeded.` Use `--demo` only for testing and the live demo.

**Step 5. Start the application**

```powershell
flask --app app run
```

Open **http://127.0.0.1:5000** in your browser. Keep the terminal running while you use the application. Press `Ctrl + C` in the terminal to stop it. To run other commands while the application is running, open a second terminal with the **+** button.

---

## Sample Accounts

Created only by `python seed.py --demo`. They are for local testing and the demo, never for production.

| Role | School ID | Password |
|---|---|---|
| Administrator | `ADM-0001` | the value of `ADMIN_PASSWORD` (or the one printed by `seed.py`) |
| Student | `2025-2-00001` | `Student#123` |
| Professor/Staff | `EMP-0001` | `Prof#12345` |
| Maintenance | `MNT-0001` | `Maint#12345` |

---

## Quick Demo

1. Log in as the **Student**. The campus map opens.
2. Click a building (JPL, COECSA, or Sotero), then click a green locker and submit a request.
3. Log out and log in as the **Administrator**.
4. Open **Requests** and approve the request.
5. Open the **Activity Log** to see the recorded actions.
6. Log back in as the Student and open **My Locker** to see the assigned locker and its fee.

---

## Using a MySQL Password

Put the password in `.env` as `DB_PASSWORD=...` (or set the `DB_PASSWORD` environment variable). If MySQL refuses the password, the application asks for it once in the terminal. A typed password is kept in memory only and is never written to a file. In Step 3, add `-p` after `-u root` if your root user has a password.

---

## Using the Application

### As a student

| Page | What you can do |
|---|---|
| Campus map | Hover over a building to highlight it and click it to open its lockers |
| Building page | See every locker drawn as a cabinet, grouped by floor, with its status. Click an available locker to request it |
| Request form | Choose Semester (until the semester ends) or Monthly (1 or more months, within the semester). The fee preview updates as you choose |
| My Locker | See your pending request, or your assigned locker with its dates and fee. Cancel a pending request |

A student can have only one pending request and one active locker at a time.

### As an administrator

| Page | What you can do |
|---|---|
| Dashboard | See locker counts by status, the requests waiting for review, and the latest activity |
| Requests | Approve or reject pending requests. Requests that have waited more than 3 days are marked FLAGGED |
| Lockers | Work on the cabinet drawing of one building. Click a locker to edit it, release it, mark it Under Maintenance, or remove it. A new locker can be added from the same page |
| Settings | Change the daily rate and add or update semesters. Also holds the accessibility switches (color-blind mode and night mode) |
| Activity Log | Read the latest 200 actions, including actions that were blocked and the rule that blocked them |

---

## Business Rules

The system enforces these rules. The most important ones are also protected by the database itself.

| Rule | Where it is enforced |
|---|---|
| Only an Available locker can be requested | Application logic |
| A user can have only one Pending request | Application logic and a unique database index |
| A locker can have only one Pending request | Unique database index |
| A user can have only one active locker | Application logic and a unique database index |
| A locker can have only one active assignment | Unique database index |
| A request cannot be made for a semester that has already ended | Application logic |
| A monthly request must be between 1 month and the months left in the semester | Application logic and a database CHECK constraint |
| Only an Available locker can be removed | Application logic |
| Only the owner of a request can cancel it | Application logic |
| Role permissions (a student cannot open administrator pages) | Role checks in `app.py` and `models.py` |

Every approval, rejection, cancellation, release, and blocked attempt is written to the activity log. Approvals and requests run as database transactions, so a failure in the middle never leaves a half-saved result.

---

## Fee Computation

The fee is the daily rate multiplied by the number of days rented. Dates are set by the system, never typed in by the user.

- **Start date:** the approval date, or the semester start date if the semester has not begun yet.
- **End date:** the semester end date for the Semester plan. For the Monthly plan, the end date is the chosen number of months after the start, and never later than the semester end.
- **Days:** counted from the start date to the end date, including both days.
- **Fee:** daily rate multiplied by days, rounded to two decimal places.

The rate used is saved with each assignment. Changing the daily rate later does not change existing assignments.

**Example** with a rate of 5.00 per day and a semester ending on December 19:

| Plan | Approved on | Period | Days | Fee |
|---|---|---|---|---|
| Semester | September 1 | September 1 to December 19 | 110 | 550.00 |
| Monthly, 2 months | September 1 | September 1 to October 31 | 61 | 305.00 |

Fees are non-refundable and each assignment covers one semester.

---

## Database Design

The database is named `lockerlog` and has seven tables.

| Table | Purpose |
|---|---|
| `users` | Accounts with a hashed password and a role (Student or Administrator) |
| `lockers` | Every locker with its building, floor, and status |
| `semesters` | Semester names and dates, two per school year |
| `settings` | Editable values, currently the daily rate (default 5.00) |
| `rental_requests` | Each request with its status (Pending, Approved, Rejected, Cancelled) and plan |
| `assignments` | An approved request turned into a rental, with dates, rate, fee, and status (Active, Expired, Released) |
| `activity_log` | One row per action, including blocked actions and the reason |

Passwords are stored as hashes, never as plain text. MySQL has no partial indexes, so `rental_requests` and `assignments` use generated columns that hold a value only while a request is pending or an assignment is live. A unique index on those columns is what stops duplicates.

---

## Project Structure

| Path | Purpose |
|---|---|
| `app.py` | Flask routes and role checks |
| `models.py` | Abstract `User` and its subclasses (Student, ProfessorStaff, Maintenance, Administrator), `UserFactory`, and the serializable records (Locker, Semester, RentalRequest, Assignment) |
| `db.py` | Database connection and query helpers |
| `config.py` | Settings and the MySQL password lookup |
| `schema.sql` | Database tables and constraints |
| `seed.py` | Starting data: lockers, semesters, and sample accounts |
| `requirements.txt` | Python packages to install |
| `services/rentals.py` | Request, approval, cancellation, release, expiry, and maintenance logic |
| `services/fees.py` | Daily rate, fee computation and the rental plan strategies |
| `services/backup.py` | JSON backup and restore of objects |
| `services/exports.py` | CSV export and import, text summary |
| `tests/` | pytest tests (unit tests and end-to-end tests) |
| `.env.example` | Template for the local settings file |
| `services/campus.py` | Campus map data: building outlines and locker status groups |
| `templates/` | HTML pages (Jinja2 with Tailwind classes), including the `admin/` pages |
| `static/css/` | Custom styles, including `dark.css` for night mode |
| `static/js/` | Campus map, block animations, snow effect, fee preview, and `theme.js` for night mode |
| `static/img/` | The campus drawing used by the map |
| `docs/` | Code guide |

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Access denied for user 'root'` | Wrong MySQL password. Restart the application and type it again at the prompt. See [Using a MySQL Password](#using-a-mysql-password) |
| `Can't connect to MySQL server` | MySQL is not running. Start it from `services.msc` (usually named `MySQL80`) |
| `Unknown database 'lockerlog'` | Repeat Step 3 |
| `ModuleNotFoundError` | Repeat Step 2 |
| `flask` is not recognized | Run `python -m flask --app app run` instead |
| `python` is not recognized | Reinstall Python, tick "Add Python to PATH", then restart VS Code |
| Terminal is not in the project folder | Use **File, Open Folder**, select the project folder, then open a new terminal |
| Invalid login with the correct password | The seed did not run. Repeat Step 4 |
| Page appears unstyled | Check your internet connection. Tailwind CSS is loaded from a CDN |
| The MySQL password is wrong | Fix `DB_PASSWORD` in `.env`, or type it when the terminal asks |

---

## Notes and Assumptions

- The semester dates in `seed.py` are placeholders. Replace them with the real academic calendar, either in `seed.py` or on the Settings page.
- The default rate is 5.00 per day. An administrator can change it on the Settings page.
- Tailwind CSS is loaded through the Play CDN, which is intended for development. For production, build a static CSS file with the Tailwind CLI.
- `SECRET_KEY`, the database password and the administrator password come from `.env` or the environment. Set a fixed `SECRET_KEY` in production so sessions survive a restart. Use a protected database user instead of `root`. Never zip or commit `.env`, `backups/` or `exports/`.
- Expired assignments are updated whenever an administrator opens the dashboard or the Lockers page. For a large deployment, run this check on a schedule instead.
- `backups/` and `exports/` are created automatically and are git-ignored.

---

## Running the tests

```powershell
pip install pytest
python -m pytest tests -v                      # unit tests (no database needed)
$env:LOCKERLOG_TEST_DB='1'; $env:DB_NAME='lockerlog_test'; python -m pytest tests -v   # adds end-to-end tests
```

The end-to-end tests rebuild the `lockerlog_test` database, never `lockerlog`.
