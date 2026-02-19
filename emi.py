from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
from typing import Any


@dataclass
class EMI:
    name: str
    lender: str
    amount: float
    due_date: date
    notes: str = ""

    def to_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "lender": self.lender,
            "amount": self.amount,
            "due_date": self.due_date.isoformat(),
            "notes": self.notes,
        }

    @staticmethod
    def from_json(payload: dict[str, Any]) -> "EMI":
        return EMI(
            name=str(payload["name"]),
            lender=str(payload.get("lender", "")),
            amount=float(payload["amount"]),
            due_date=date.fromisoformat(str(payload["due_date"])),
            notes=str(payload.get("notes", "")),
        )


def load_emis(path: Path) -> list[EMI]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return sorted([EMI.from_json(item) for item in raw], key=lambda e: e.due_date)


def save_emis(path: Path, emis: list[EMI]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump([emi.to_json() for emi in emis], f, indent=2)


def add_emi(path: Path, emi: EMI) -> None:
    emis = load_emis(path)
    emis.append(emi)
    save_emis(path, sorted(emis, key=lambda e: e.due_date))


def emis_due_in_month(emis: list[EMI], today: date) -> list[EMI]:
    return [e for e in emis if e.due_date.year == today.year and e.due_date.month == today.month]
