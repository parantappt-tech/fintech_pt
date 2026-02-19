# Credit Card Bill Reminder Agent

This project helps you track:

1. Credit-card bills and reminders.
2. EMI dues for the month.
3. Credit-card cash-withdrawal cycles used to rotate debt between cards.
4. Interest + fee loss from those withdrawal cycles.

## Key dashboard for your use case

The UI now includes a **Credit Card Withdrawal Interest-Loss Dashboard** that shows:

- Total interest loss.
- Total withdrawal fees.
- Total combined loss.
- A transaction table with card, amount, dates, APR, days outstanding, interest, fees, and total loss.

This is designed for the situation where you pay one card, withdraw from another card, and repeat.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
cp config.example.json config.json
python agent.py --run-once
python ui.py --port 8080
```

Open `http://localhost:8080`.

## Configuration

In `config.json`:

- `storage_path`: bill snapshots path.
- `emi.storage_path`: EMI dataset path.
- `cashflow.storage_path`: cash-withdrawal cycle dataset path.
- `reminder.currency`: amount currency (default `INR`).
- `reminder.days_before_due`: bill reminder offsets.

## Feeding data

### EMI

- Use **Add EMI** form in UI, or
- Maintain `data/emis.json`.

### Cash-withdrawal cycles (for interest-loss tracking)

Use **Add credit-card withdrawal cycle** form in UI and enter:

- card name
- withdrawn amount
- withdrawal date
- settled date (date you paid that withdrawal)
- APR %
- fee % and/or fixed fee
- notes

Data is persisted to `cashflow.storage_path` (default `data/cash_advances.json`).

## EMI reminders

Each agent cycle prints all EMIs due in the current month.

## UI mode

```bash
python ui.py   --storage-path data/bills.json   --emi-storage-path data/emis.json   --cashflow-storage-path data/cash_advances.json   --currency INR
```
