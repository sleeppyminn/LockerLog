"""OOP tests: abstraction, encapsulation, inheritance, polymorphism, Factory. No database needed."""
import pytest
from werkzeug.security import generate_password_hash
from models import (User, Borrower, Student, ProfessorStaff, Maintenance, Administrator,
                    UserFactory, create_user)


def row(role, sid="X-1", pw="Pass#123"):
    return {"school_id": sid, "name": "Test", "email": "t@lpu.test",
            "password_hash": generate_password_hash(pw), "role": role}


def test_user_is_abstract():
    with pytest.raises(TypeError):
        User("1", "n", "e", "h")


def test_factory_builds_each_subclass():
    expected = {"Student": Student, "Professor/Staff": ProfessorStaff,
                "Maintenance": Maintenance, "Administrator": Administrator}
    for role, cls in expected.items():
        assert type(UserFactory.create(row(role))) is cls
    assert create_user(row("Student")).ROLE == "Student"


def test_factory_rejects_unknown_role():
    with pytest.raises(ValueError):
        UserFactory.create(row("Janitor"))


def test_inheritance():
    assert issubclass(Student, Borrower) and issubclass(ProfessorStaff, Borrower)
    assert issubclass(Borrower, User) and issubclass(Maintenance, User) and issubclass(Administrator, User)
    assert not issubclass(Maintenance, Borrower)


def test_polymorphism_same_call_different_answer():
    users = [UserFactory.create(row(r)) for r in UserFactory.roles()]
    answers = {u.ROLE: (u.can("review_requests"), u.dashboard_route()) for u in users}
    assert answers["Administrator"] == (True, "/admin")
    assert answers["Student"] == (False, "/campus")
    assert answers["Professor/Staff"] == (False, "/campus")
    assert answers["Maintenance"] == (False, "/maintenance")


def test_maintenance_can_only_view_and_set_status():
    m = UserFactory.create(row("Maintenance"))
    assert m.permissions() == {"view_availability", "set_maintenance_status"}
    assert not m.can("manage_lockers") and not m.can("request_locker")


def test_encapsulation_password_hash_is_hidden_and_properties_read_only():
    u = UserFactory.create(row("Student", pw="Pass#123"))
    assert u.verify_password("Pass#123") and not u.verify_password("wrong")
    assert not hasattr(u, "password_hash")
    with pytest.raises(AttributeError):
        u.school_id = "other"
    with pytest.raises(AttributeError):
        u.name = "other"
    assert u.school_id == "X-1" and u.name == "Test"
