from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date
import email
import imaplib
import os
import re
from typing import Any


@dataclass
class Bill:
    provider_name: str
    account_last4: str
    statement_amount: float
    due_date: date
    fetched_at: str

    def key(self) -> str:
        return f"{self.provider_name}:{self.account_last4}:{self.due_date.isoformat()}"

    def to_json(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["due_date"] = self.due_date.isoformat()
        return payload


class BaseProvider:
    def fetch_latest_bill(self) -> Bill | None:
        raise NotImplementedError


class MockProvider(BaseProvider):
    def __init__(self, config: dict[str, Any], now_iso: str):
        self.config = config
        self.now_iso = now_iso

    def fetch_latest_bill(self) -> Bill | None:
        return Bill(
            provider_name=self.config["name"],
            account_last4=str(self.config.get("account_last4", "0000")),
            statement_amount=float(self.config["statement_amount"]),
            due_date=date.fromisoformat(self.config["due_date"]),
            fetched_at=self.now_iso,
        )


class EmailStatementProvider(BaseProvider):
    def __init__(self, config: dict[str, Any], now_iso: str):
        self.config = config
        self.now_iso = now_iso

    def fetch_latest_bill(self) -> Bill | None:
        password = os.environ.get(self.config["password_env"])
        if not password:
            raise RuntimeError(
                f"Missing environment variable: {self.config['password_env']}"
            )

        mail = imaplib.IMAP4_SSL(self.config["host"], int(self.config.get("port", 993)))
        try:
            mail.login(self.config["username"], password)
            mail.select(self.config.get("mailbox", "INBOX"))

            criteria = ["ALL"]
            if self.config.get("search_from"):
                criteria.extend(["FROM", f'"{self.config["search_from"]}"'])
            if self.config.get("search_subject_contains"):
                criteria.extend(
                    ["SUBJECT", f'"{self.config["search_subject_contains"]}"']
                )

            status, data = mail.search(None, *criteria)
            if status != "OK" or not data or not data[0]:
                return None

            latest_id = data[0].split()[-1]
            status, msg_data = mail.fetch(latest_id, "(RFC822)")
            if status != "OK" or not msg_data:
                return None

            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)
            body = self._extract_text(msg)

            due_date = self._extract(self.config["due_date_regex"], body)
            amount = self._extract(self.config["amount_regex"], body)
            account_last4 = self._extract(
                self.config.get("account_last4_regex", r"([0-9]{4})"), body
            )

            return Bill(
                provider_name=self.config["name"],
                account_last4=account_last4,
                statement_amount=float(amount),
                due_date=date.fromisoformat(due_date),
                fetched_at=self.now_iso,
            )
        finally:
            try:
                mail.logout()
            except Exception:
                pass

    @staticmethod
    def _extract(pattern: str, text: str) -> str:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            raise ValueError(f"Could not parse pattern: {pattern}")
        return match.group(1).strip()

    @staticmethod
    def _extract_text(msg: email.message.Message) -> str:
        if msg.is_multipart():
            parts = []
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        parts.append(payload.decode(errors="ignore"))
            return "\n".join(parts)
        payload = msg.get_payload(decode=True)
        return payload.decode(errors="ignore") if payload else ""


def provider_factory(config: dict[str, Any], now_iso: str) -> BaseProvider:
    provider_type = config["type"]
    if provider_type == "mock":
        return MockProvider(config, now_iso)
    if provider_type == "email_imap":
        return EmailStatementProvider(config, now_iso)
    raise ValueError(f"Unsupported provider type: {provider_type}")
