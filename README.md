# Credit Card Bill Reminder Agent

This project provides a Python-based agent that:

1. Fetches monthly credit-card bill details from configurable providers.
2. Stores bill snapshots locally.
3. Sends reminder notifications before the due date.

## What it does

- Polls all configured providers for the latest bill.
- Normalizes bills into a single structure.
- Tracks bills in `data/bills.json`.
- Sends reminders N days before due date (for example, 7/3/1 days before).

## Current provider implementations

- **MockProvider**: local sample data for testing.
- **EmailStatementProvider**: parses statement notifications from an IMAP inbox (useful when banks email statement summaries).

> Most banks do not expose a public API for statement retrieval. In practice, many automations rely on statement emails or third-party aggregators.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
cp config.example.json config.json
python agent.py --run-once
```

## Configuration

Update `config.json`:

- `providers`: list of bill sources.
- `reminder.days_before_due`: offsets to notify.
- `reminder.channels.console`: print reminders.
- `reminder.channels.smtp`: optional email sending.

## Run modes

- `python agent.py --run-once`: one cycle, useful for cron.
- `python agent.py --loop --interval-minutes 360`: long-running mode.

## Suggested deployment

Use cron (recommended) to run hourly or daily:

```cron
0 9 * * * /path/to/.venv/bin/python /path/to/agent.py --run-once --config /path/to/config.json
```

## Security notes

- Use app-specific passwords for IMAP/SMTP.
- Restrict file permissions for `config.json`.
- Avoid storing plaintext secrets in git.
