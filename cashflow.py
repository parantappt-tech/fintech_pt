from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
from typing import Any


@dataclass
class CashAdvance:
    card_name: str
    amount: float
    withdrawal_date: date
    settled_date: date
    apr_percent: float
    fee_percent: float = 0.0
    fixed_fee: float = 0.0
    notes: str = ""

    @property
    def days_outstanding(self) -> int:
        return max((self.settled_date - self.withdrawal_date).days, 0)

    @property
    def interest_loss(self) -> float:
        return self.amount * (self.apr_percent / 100.0) * (self.days_outstanding / 365.0)

    @property
    def fee_loss(self) -> float:
        return (self.amount * (self.fee_percent / 100.0)) + self.fixed_fee

    @property
    def total_loss(self) -> float:
        return self.interest_loss + self.fee_loss

    def to_json(self) -> dict[str, Any]:
        return {
            "card_name": self.card_name,
            "amount": self.amount,
            "withdrawal_date": self.withdrawal_date.isoformat(),
            "settled_date": self.settled_date.isoformat(),
            "apr_percent": self.apr_percent,
            "fee_percent": self.fee_percent,
            "fixed_fee": self.fixed_fee,
            "notes": self.notes,
        }

    @staticmethod
    def from_json(payload: dict[str, Any]) -> "CashAdvance":
        return CashAdvance(
            card_name=str(payload["card_name"]),
            amount=float(payload["amount"]),
            withdrawal_date=date.fromisoformat(str(payload["withdrawal_date"])),
            settled_date=date.fromisoformat(str(payload["settled_date"])),
            apr_percent=float(payload.get("apr_percent", 42.0)),
            fee_percent=float(payload.get("fee_percent", 0.0)),
            fixed_fee=float(payload.get("fixed_fee", 0.0)),
            notes=str(payload.get("notes", "")),
        )


def load_cash_advances(path: Path) -> list[CashAdvance]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return [CashAdvance.from_json(item) for item in raw]


def save_cash_advances(path: Path, items: list[CashAdvance]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump([item.to_json() for item in items], f, indent=2)


def add_cash_advance(path: Path, item: CashAdvance) -> None:
    items = load_cash_advances(path)
    items.append(item)
    save_cash_advances(path, sorted(items, key=lambda x: x.withdrawal_date))


def total_loss(items: list[CashAdvance]) -> float:
    return sum(item.total_loss for item in items)
