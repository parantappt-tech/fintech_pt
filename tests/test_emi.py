from datetime import date
from pathlib import Path

from emi import EMI, add_emi, emis_due_in_month, load_emis


def test_add_and_load_emi(tmp_path: Path):
    path = tmp_path / "emis.json"
    add_emi(
        path,
        EMI("Laptop Loan", "SBI", 4500.0, date(2026, 1, 10), "monthly"),
    )

    items = load_emis(path)
    assert len(items) == 1
    assert items[0].name == "Laptop Loan"


def test_emis_due_in_month_filters_current_month():
    emis = [
        EMI("Bike", "A", 1000, date(2026, 1, 10)),
        EMI("Phone", "B", 800, date(2026, 2, 10)),
    ]

    due = emis_due_in_month(emis, date(2026, 1, 1))

    assert len(due) == 1
    assert due[0].name == "Bike"
