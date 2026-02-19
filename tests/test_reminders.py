from datetime import date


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
