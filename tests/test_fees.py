"""Fee rules and the Strategy pattern (rental plans). No database needed."""
from datetime import date
from decimal import Decimal
import pytest
from services.fees import (compute_assignment, add_months, months_available, SemesterPlan,
                           MonthlyPlan, PLAN_STRATEGIES, RentalPlan)

SEM = {"date_start": date(2026, 8, 17), "date_end": date(2026, 12, 19)}


def test_semester_fee_counts_both_days():
    start, end, days, fee = compute_assignment(SEM, date(2026, 9, 1), Decimal("5.00"))
    assert (start, end, days, fee) == (date(2026, 9, 1), date(2026, 12, 19), 110, Decimal("550.00"))


def test_start_is_semester_start_if_approved_early():
    start, *_ = compute_assignment(SEM, date(2026, 7, 1), Decimal("5.00"))
    assert start == date(2026, 8, 17)


def test_monthly_plan_two_months():
    start, end, days, fee = compute_assignment(SEM, date(2026, 9, 1), Decimal("5.00"), months=2)
    assert (end, days, fee) == (date(2026, 10, 31), 61, Decimal("305.00"))


def test_monthly_plan_never_passes_semester_end():
    _, end, *_ = compute_assignment(SEM, date(2026, 12, 1), Decimal("5.00"), months=6)
    assert end == date(2026, 12, 19)


def test_ended_semester_is_rejected():
    with pytest.raises(ValueError):
        compute_assignment(SEM, date(2026, 12, 19), Decimal("5.00"))


def test_rate_is_rounded_to_two_decimals():
    *_, fee = compute_assignment(SEM, date(2026, 12, 18), Decimal("4.333"))
    assert fee == Decimal("8.67")


def test_add_months_clamps_end_of_month():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)


def test_months_available_is_at_least_one():
    assert months_available(SEM, date(2026, 12, 10)) == 1
    assert months_available(SEM, date(2026, 8, 17)) == 5   # counts the partial last month


def test_strategies_share_one_interface():
    assert set(PLAN_STRATEGIES) == {"Semester", "Monthly"}
    for plan in PLAN_STRATEGIES.values():
        assert isinstance(plan, RentalPlan)
    assert SemesterPlan().end_date(date(2026, 9, 1), date(2026, 12, 19)) == date(2026, 12, 19)
    assert MonthlyPlan().end_date(date(2026, 9, 1), date(2026, 12, 19), 1) == date(2026, 9, 30)
    with pytest.raises(TypeError):
        RentalPlan()
