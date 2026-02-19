from datetime import date

from cashflow import CashAdvance
from emi import EMI
from ui import render_bill_list_page


def test_render_bill_list_page_shows_dashboard_and_rows():
    page = render_bill_list_page(
        [
            {
                "provider_name": "Card A",
                "account_last4": "1111",
                "statement_amount": 123.45,
                "due_date": "2026-01-08",
                "fetched_at": "2026-01-01T00:00:00",
            }
        ],
        [EMI("Bike Loan", "HDFC", 3500, date(2026, 1, 12), "Auto-debit")],
        [
            CashAdvance(
                "Card A",
                10000,
                date(2026, 1, 1),
                date(2026, 1, 31),
                42,
                2,
                100,
                "Rotation",
            )
        ],
    )

    assert "Credit Card Withdrawal Interest-Loss Dashboard" in page
    assert "Total interest loss" in page
    assert "Total withdrawal fees" in page
    assert "Total loss (interest + fees)" in page
    assert "Rotation" in page
    assert "₹" in page
