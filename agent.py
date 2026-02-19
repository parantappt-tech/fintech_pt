from __future__ import annotations

import argparse
from datetime import datetime, date
import json
from pathlib import Path
import time
from typing import Any

from emi import load_emis
from providers import Bill, provider_factory
from reminders import ReminderService


def load_config(path: str) -> dict[str, Any]:
    config_path = Path(path)
    with open(config_path, "r", encoding="utf-8") as f:
        if config_path.suffix.lower() == ".json":
            return json.load(f)

        try:
            import yaml  # type: ignore
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "YAML config requires PyYAML. Either install dependencies or use a JSON config file."
            ) from exc

        return yaml.safe_load(f)


def load_existing_bills(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return {item["key"]: item for item in raw}


def save_bills(path: Path, bills: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(list(bills.values()), f, indent=2)


def run_cycle(config: dict[str, Any]) -> None:
    now = datetime.utcnow().isoformat()
    today = date.today()
    storage_path = Path(config["storage_path"])

    persisted = load_existing_bills(storage_path)
    fresh: list[Bill] = []

    for provider_cfg in config.get("providers", []):
        provider = provider_factory(provider_cfg, now)
        bill = provider.fetch_latest_bill()
        if bill:
            fresh.append(bill)
            payload = bill.to_json()
            payload["key"] = bill.key()
            persisted[bill.key()] = payload

    save_bills(storage_path, persisted)

    reminder_service = ReminderService(config["reminder"])
    reminders = reminder_service.build_due_reminders(fresh, today)
    reminder_service.send(reminders)

    emi_storage_path = Path(config.get("emi", {}).get("storage_path", "data/emis.json"))
    reminder_service.send_monthly_emi_reminders(load_emis(emi_storage_path), today)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch credit card bills and send due-date reminders"
    )
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--run-once", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--interval-minutes", type=int, default=360)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)

    if args.run_once or not args.loop:
        run_cycle(config)
        return

    while True:
        run_cycle(config)
        time.sleep(args.interval_minutes * 60)


if __name__ == "__main__":
    main()
