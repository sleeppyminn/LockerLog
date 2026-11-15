import calendar
from datetime import date, timedelta
from decimal import Decimal
from db import query

PLANS = ("Semester", "Monthly")      # how a locker can be rented


def get_rate_per_day():
    row = query("SELECT setting_value FROM settings WHERE setting_key=%s",
                ("rate_per_day",), one=True)
    return Decimal(row["setting_value"])


def add_months(day, months):
    """Same day of the month, `months` later (clamped: Jan 31 + 1 month = Feb 28/29)."""
    m = day.month - 1 + months
    year, month = day.year + m // 12, m % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def months_available(semester, from_date):
    """How many whole-or-partial months can still be rented in this semester (at least 1)."""
    start = max(from_date, semester["date_start"])
    n = 1
    while add_months(start, n) <= semester["date_end"]:
        n += 1
    return n


def compute_assignment(semester, approval_date, rate_per_day, months=None):
    """Return (date_start, date_end, days, total_fee), prorated from the approval date.

    months=None -> whole semester: until the semester ends.
    months=N    -> monthly plan: N months from the start, never past the semester end."""
    sem_start, sem_end = semester["date_start"], semester["date_end"]  # date objects
    start = max(approval_date, sem_start)
    if start >= sem_end:
        raise ValueError("Semester has already ended")
    end = sem_end
    if months:
        end = min(sem_end, add_months(start, months) - timedelta(days=1))
    days = (end - start).days + 1
    return start, end, days, (rate_per_day * days).quantize(Decimal("0.01"))
