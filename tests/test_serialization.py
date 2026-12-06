"""Object serialization: to_dict / from_dict round trip and a JSON file round trip."""
import json
from datetime import date
from decimal import Decimal
from models import Locker, Semester, RentalRequest, Assignment

SAMPLES = [
    Locker("COE-201", "COECSA", 2, "Assigned"),
    Semester("2026-2027-1", "2026-2027", 1, date(2026, 8, 17), date(2026, 12, 19)),
    RentalRequest("REQ-1", "2025-2-00001", "COE-201", "2026-2027-1", date(2026, 10, 22), "Approved", "Monthly", 2),
    RentalRequest("REQ-2", "2025-2-00002", "COE-202", "2026-2027-1", date(2026, 10, 22), "Pending", "Semester", None),
    Assignment("ASG-1", "REQ-1", "2025-2-00001", "COE-201", "2026-2027-1", date(2026, 10, 22),
               date(2026, 12, 19), Decimal("5.00"), Decimal("295.00"), "Active", "ADM-0001"),
]


def test_each_object_survives_a_round_trip():
    for obj in SAMPLES:
        assert type(obj).from_dict(obj.to_dict()) == obj


def test_dict_is_json_safe():
    for obj in SAMPLES:
        json.dumps(obj.to_dict())          # would raise if a date or Decimal were left in


def test_objects_survive_a_json_file(tmp_path):
    path = tmp_path / "backup.json"
    path.write_text(json.dumps([o.to_dict() for o in SAMPLES if isinstance(o, Assignment)]))
    restored = [Assignment.from_dict(d) for d in json.loads(path.read_text())]
    assert restored[0].total_fee == Decimal("295.00") and restored[0].date_end == date(2026, 12, 19)
