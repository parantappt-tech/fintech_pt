from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import os
import smtplib
from email.mime.text import MIMEText
from typing import Any

from emi import EMI
from providers import Bill


@dataclass
class Reminder:
    bill: Bill
    days_left: int


class ReminderService:
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.currency = str(config.get("currency", "INR")).upper()
        self.currency_symbol = "₹" if self.currency == "INR" else self.currency

    def build_due_reminders(self, bills: list[Bill], today: date) -> list[Reminder]:
        offsets = set(int(x) for x in self.config["days_before_due"])
        reminders: list[Reminder] = []
        for bill in bills:
            days_left = (bill.due_date - today).days
            if days_left in offsets:
                reminders.append(Reminder(bill=bill, days_left=days_left))
        return reminders

    def send(self, reminders: list[Reminder]) -> None:
        if not reminders:
            return
        channels = self.config.get("channels", {})
        if channels.get("console", True):
            for reminder in reminders:
                print(self._format(reminder))

        smtp_cfg = channels.get("smtp", {})
        if smtp_cfg.get("enabled"):
            self._send_smtp(reminders, smtp_cfg)

    def send_monthly_emi_reminders(self, emis: list[EMI], today: date) -> None:
        monthly = [e for e in emis if e.due_date.year == today.year and e.due_date.month == today.month]
        if not monthly:
            return

        print(f"[EMI REMINDER] EMIs due in {today.strftime('%B %Y')}:")
        for emi in monthly:
            print(
                f"- {emi.name} ({emi.lender}) • {self.currency_symbol}{emi.amount:.2f} • "
                f"Due {emi.due_date.isoformat()}"
            )

    def _format(self, reminder: Reminder) -> str:
        bill = reminder.bill
        return (
            "[PAYMENT REMINDER] "
            f"{bill.provider_name} • ****{bill.account_last4} • "
            f"Amount {self.currency_symbol}{bill.statement_amount:.2f} • "
            f"Due {bill.due_date.isoformat()} ({reminder.days_left} day(s) left)"
        )

    def _send_smtp(self, reminders: list[Reminder], smtp_cfg: dict[str, Any]) -> None:
        password = os.environ.get(smtp_cfg["password_env"])
        if not password:
            raise RuntimeError(
                f"Missing environment variable: {smtp_cfg['password_env']}"
            )

        body = "\n".join(self._format(r) for r in reminders)
        msg = MIMEText(body)
        msg["Subject"] = "Credit card bill reminder"
        msg["From"] = smtp_cfg["from_email"]
        msg["To"] = smtp_cfg["to_email"]

        with smtplib.SMTP(smtp_cfg["host"], int(smtp_cfg.get("port", 587))) as server:
            server.starttls()
            server.login(smtp_cfg["username"], password)
            server.sendmail(
                smtp_cfg["from_email"], [smtp_cfg["to_email"]], msg.as_string()
            )
