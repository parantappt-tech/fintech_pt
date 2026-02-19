from datetime import date
from pathlib import Path

from cashflow import CashAdvance, add_cash_advance, load_cash_advances, total_loss


def test_cash_advance_loss_calculation():
    item = CashAdvance(
        card_name="Card A",
        amount=10000,
        withdrawal_date=date(2026, 1, 1),
        settled_date=date(2026, 1, 31),
        apr_percent=42,
        fee_percent=2,
        fixed_fee=100,
    )

    assert item.days_outstanding == 30
    assert round(item.interest_loss, 2) == 345.21
    assert round(item.fee_loss, 2) == 300.00
    assert round(item.total_loss, 2) == 645.21


def test_add_and_load_cash_advance(tmp_path: Path):
    path = tmp_path / "cash.json"
    add_cash_advance(
        path,
        CashAdvance(
            card_name="Card A",
            amount=5000,
            withdrawal_date=date(2026, 1, 5),
            settled_date=date(2026, 1, 20),
            apr_percent=40,
        ),
    )

    items = load_cash_advances(path)

    assert len(items) == 1
    assert items[0].card_name == "Card A"
    assert total_loss(items) > 0
