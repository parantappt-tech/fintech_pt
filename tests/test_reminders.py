from datetime import date

from emi import EMI
from providers import Bill
from reminders import ReminderService


def test_build_due_reminders_filters_only_selected_offsets():
    service = ReminderService({"days_before_due": [7, 3, 1], "channels": {"console": False}})
    bills = [
        Bill("Card A", "1111", 100.0, date(2026, 1, 8), "t"),
        Bill("Card B", "2222", 200.0, date(2026, 1, 5), "t"),
    ]

    reminders = service.build_due_reminders(bills, today=date(2026, 1, 1))

    assert len(reminders) == 1
    assert reminders[0].bill.provider_name == "Card A"
    assert reminders[0].days_left == 7


def test_reminder_format_uses_inr_by_default():
    service = ReminderService({"days_before_due": [1], "channels": {"console": False}})
    reminder = service.build_due_reminders(
        [Bill("Card A", "1111", 100.0, date(2026, 1, 2), "t")],
        today=date(2026, 1, 1),
    )[0]

    formatted = service._format(reminder)

    assert "Amount ₹100.00" in formatted


def test_monthly_emi_reminder_prints_current_month_only(capsys):
    service = ReminderService({"days_before_due": [1], "channels": {"console": False}})
    emis = [
        EMI("Bike", "A", 1000, date(2026, 1, 10)),
        EMI("Phone", "B", 900, date(2026, 2, 10)),
    ]

    service.send_monthly_emi_reminders(emis, date(2026, 1, 1))

    out = capsys.readouterr().out
    assert "EMIs due in January 2026" in out
    assert "Bike" in out
    assert "Phone" not in out
