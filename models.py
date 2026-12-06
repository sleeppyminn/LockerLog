"""Domain classes of LockerLog.

OOP concepts shown in this file
  * Abstraction    - User is an abstract base class (ABC). permissions() and dashboard_route()
                     are abstract: every account type MUST supply them.
  * Encapsulation  - account data is kept in protected/private attributes and read through
                     read-only properties. The password hash is name-mangled (__password_hash)
                     and can only be used through verify_password().
  * Inheritance    - Borrower(User), Student(Borrower), ProfessorStaff(Borrower),
                     Maintenance(User), Administrator(User).
  * Polymorphism   - routes call user.can(action) and user.dashboard_route() on any account;
                     each subclass answers in its own way.
  * Design pattern - Factory: UserFactory builds the right subclass from a database row.
  * Serialization  - Locker, Semester, RentalRequest and Assignment can turn themselves into
                     plain dictionaries (to_dict) and rebuild themselves (from_dict). The backup
                     service writes those dictionaries to a JSON file and restores them.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict, fields
from datetime import date, datetime
from decimal import Decimal

from werkzeug.security import check_password_hash


# ---------------------------------------------------------------- accounts
class User(ABC):
    """Abstract base class: attributes and behavior shared by every account type."""
    ROLE = "User"

    def __init__(self, school_id, name, email, password_hash):
        self._school_id = school_id            # protected: read through properties below
        self._name = name
        self._email = email
        self.__password_hash = password_hash   # private (name-mangled): never exposed

    # read-only properties (no setters, so outside code cannot overwrite them)
    @property
    def school_id(self):
        return self._school_id

    @property
    def name(self):
        return self._name

    @property
    def email(self):
        return self._email

    def verify_password(self, raw_password):
        """The only way to use the password hash."""
        return check_password_hash(self.__password_hash, raw_password)

    @abstractmethod
    def permissions(self):
        """Set of actions this account type may do."""

    @abstractmethod
    def dashboard_route(self):
        """Page this account type lands on after login."""

    def can(self, action):                     # NOT overridden: same call, different answer
        return action in self.permissions()

    def __repr__(self):
        return f"<{type(self).__name__} {self._school_id}>"


class Borrower(User):
    """Shared behavior of users who can rent a locker."""
    def permissions(self):
        return {"view_availability", "request_locker", "cancel_request", "view_own_locker"}

    def dashboard_route(self):
        return "/campus"


class Student(Borrower):
    ROLE = "Student"


class ProfessorStaff(Borrower):
    ROLE = "Professor/Staff"


class Maintenance(User):
    ROLE = "Maintenance"

    def permissions(self):
        return {"view_availability", "set_maintenance_status"}

    def dashboard_route(self):
        return "/maintenance"


class Administrator(User):
    ROLE = "Administrator"

    def permissions(self):
        return {"view_availability", "manage_lockers", "review_requests", "release_locker",
                "view_usage", "view_activity_log", "set_maintenance_status",
                "export_data", "manage_backups"}

    def dashboard_route(self):
        return "/admin"


class UserFactory:
    """Factory pattern: callers ask for a user by role name and never pick the class themselves.
    A new role is added by writing a subclass and registering it here."""
    _registry = {c.ROLE: c for c in (Student, ProfessorStaff, Maintenance, Administrator)}

    @classmethod
    def register(cls, user_class):
        cls._registry[user_class.ROLE] = user_class
        return user_class

    @classmethod
    def roles(cls):
        return tuple(cls._registry)

    @classmethod
    def create(cls, row):
        """Build the right subclass from a database row (dict with the users columns)."""
        try:
            user_class = cls._registry[row["role"]]
        except KeyError:
            raise ValueError(f"Unknown role: {row['role']}")
        return user_class(row["school_id"], row["name"], row["email"], row["password_hash"])


create_user = UserFactory.create               # kept so app.py reads the same as before


# ---------------------------------------------------------------- records
class Serializable:
    """Mixin: turn an object into a JSON-safe dictionary and back (object serialization)."""

    def to_dict(self):
        out = {}
        for key, value in asdict(self).items():
            if isinstance(value, (date, datetime)):
                value = value.isoformat()
            elif isinstance(value, Decimal):
                value = str(value)
            out[key] = value
        return out

    @classmethod
    def from_dict(cls, data):
        kwargs = {}
        for f in fields(cls):
            value = data[f.name]
            if value is not None:
                if f.type is date:
                    value = date.fromisoformat(value)
                elif f.type is Decimal:
                    value = Decimal(value)
            kwargs[f.name] = value
        return cls(**kwargs)


@dataclass
class Locker(Serializable):
    locker_id: str
    building: str
    floor: int
    status: str = "Available"


@dataclass
class Semester(Serializable):
    semester_id: str
    school_year: str
    term: int
    date_start: date
    date_end: date


@dataclass
class RentalRequest(Serializable):
    request_id: str
    school_id: str
    locker_id: str
    semester_id: str
    date_submitted: date
    status: str
    plan: str
    months: int | None


@dataclass
class Assignment(Serializable):
    assignment_id: str
    request_id: str
    school_id: str
    locker_id: str
    semester_id: str
    date_start: date
    date_end: date
    rate_per_day: Decimal
    total_fee: Decimal
    status: str
    assigned_by: str
