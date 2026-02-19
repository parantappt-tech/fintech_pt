from __future__ import annotations

import argparse
from datetime import date
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from cashflow import CashAdvance, add_cash_advance, load_cash_advances, total_loss
from emi import EMI, add_emi, load_emis


def load_bills(storage_path: Path) -> list[dict[str, Any]]:
    if not storage_path.exists():
        return []
    with storage_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return sorted(raw, key=lambda b: (b.get("due_date", ""), b.get("provider_name", "")))


def render_bill_list_page(
    bills: list[dict[str, Any]],
    emis: list[EMI],
    advances: list[CashAdvance],
    currency_symbol: str = "₹",
) -> str:
    bill_rows = []
    for bill in bills:
        bill_rows.append(
            "<tr>"
            f"<td>{html.escape(str(bill.get('provider_name', '-')))}</td>"
            f"<td>****{html.escape(str(bill.get('account_last4', '-')))}</td>"
            f"<td>{currency_symbol}{float(bill.get('statement_amount', 0)):.2f}</td>"
            f"<td>{html.escape(str(bill.get('due_date', '-')))}</td>"
            f"<td>{html.escape(str(bill.get('fetched_at', '-')))}</td>"
            "</tr>"
        )

    emi_rows = []
    for emi in emis:
        emi_rows.append(
            "<tr>"
            f"<td>{html.escape(emi.name)}</td>"
            f"<td>{html.escape(emi.lender)}</td>"
            f"<td>{currency_symbol}{emi.amount:.2f}</td>"
            f"<td>{emi.due_date.isoformat()}</td>"
            f"<td>{html.escape(emi.notes)}</td>"
            "</tr>"
        )

    advance_rows = []
    for adv in advances:
        advance_rows.append(
            "<tr>"
            f"<td>{html.escape(adv.card_name)}</td>"
            f"<td>{currency_symbol}{adv.amount:.2f}</td>"
            f"<td>{adv.withdrawal_date.isoformat()}</td>"
            f"<td>{adv.settled_date.isoformat()}</td>"
            f"<td>{adv.days_outstanding}</td>"
            f"<td>{adv.apr_percent:.2f}%</td>"
            f"<td>{currency_symbol}{adv.interest_loss:.2f}</td>"
            f"<td>{currency_symbol}{adv.fee_loss:.2f}</td>"
            f"<td>{currency_symbol}{adv.total_loss:.2f}</td>"
            f"<td>{html.escape(adv.notes)}</td>"
            "</tr>"
        )

    bills_body = (
        "\n".join(bill_rows) if bill_rows else "<tr><td colspan='5'>No bills found yet.</td></tr>"
    )
    emis_body = "\n".join(emi_rows) if emi_rows else "<tr><td colspan='5'>No EMIs found yet.</td></tr>"
    advances_body = (
        "\n".join(advance_rows)
        if advance_rows
        else "<tr><td colspan='10'>No withdrawal cycles entered yet.</td></tr>"
    )

    total_interest = sum(a.interest_loss for a in advances)
    total_fees = sum(a.fee_loss for a in advances)
    total_combined = total_loss(advances)

    return f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Credit Card Bills + EMI Tracker</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; background: #f6f8fb; color: #102a43; }}
    h1, h2 {{ margin-bottom: 8px; }}
    .subtle {{ color: #486581; margin-bottom: 16px; }}
    .cards {{ display: grid; grid-template-columns: repeat(3, minmax(220px, 1fr)); gap: 12px; margin: 16px 0 24px; }}
    .card {{ background: white; border: 1px solid #d9e2ec; padding: 12px; border-radius: 6px; }}
    .card .value {{ font-size: 22px; font-weight: bold; margin-top: 6px; }}
    table {{ border-collapse: collapse; width: 100%; background: white; margin-bottom: 24px; }}
    th, td {{ border: 1px solid #d9e2ec; padding: 10px; text-align: left; }}
    th {{ background: #e4ecf7; }}
    tr:nth-child(even) {{ background: #f8fbff; }}
    form {{ background: white; border: 1px solid #d9e2ec; padding: 16px; margin-bottom: 24px; }}
    .row {{ display: grid; grid-template-columns: repeat(5, minmax(120px, 1fr)); gap: 12px; }}
    .row-advance {{ display: grid; grid-template-columns: repeat(8, minmax(120px, 1fr)); gap: 12px; }}
    input {{ padding: 8px; }}
    button {{ margin-top: 12px; padding: 10px 14px; }}
  </style>
</head>
<body>
  <h1>All Credit Card Bills</h1>
  <div class=\"subtle\">Base currency: {html.escape(currency_symbol)} • Total bills: {len(bills)} • Total EMIs: {len(emis)} • Withdrawal cycles: {len(advances)}</div>

  <h2>Credit Card Withdrawal Interest-Loss Dashboard</h2>
  <div class=\"cards\">
    <div class=\"card\"><div>Total interest loss</div><div class=\"value\">{currency_symbol}{total_interest:.2f}</div></div>
    <div class=\"card\"><div>Total withdrawal fees</div><div class=\"value\">{currency_symbol}{total_fees:.2f}</div></div>
    <div class=\"card\"><div>Total loss (interest + fees)</div><div class=\"value\">{currency_symbol}{total_combined:.2f}</div></div>
  </div>

  <h2>Add credit-card withdrawal cycle</h2>
  <form method=\"post\" action=\"/cash-advance\">
    <div class=\"row-advance\">
      <input name=\"card_name\" placeholder=\"Card name\" required />
      <input name=\"amount\" placeholder=\"Withdrawn amount\" type=\"number\" min=\"0\" step=\"0.01\" required />
      <input name=\"withdrawal_date\" type=\"date\" required />
      <input name=\"settled_date\" type=\"date\" required />
      <input name=\"apr_percent\" placeholder=\"APR % (e.g. 42)\" type=\"number\" min=\"0\" step=\"0.01\" required />
      <input name=\"fee_percent\" placeholder=\"Fee %" type=\"number\" min=\"0\" step=\"0.01\" value=\"0\" />
      <input name=\"fixed_fee\" placeholder=\"Fixed fee\" type=\"number\" min=\"0\" step=\"0.01\" value=\"0\" />
      <input name=\"notes\" placeholder=\"Notes\" />
    </div>
    <button type=\"submit\">Save withdrawal cycle</button>
  </form>

  <table>
    <thead>
      <tr><th>Card</th><th>Amount</th><th>Withdrawn</th><th>Settled</th><th>Days</th><th>APR</th><th>Interest loss</th><th>Fees</th><th>Total loss</th><th>Notes</th></tr>
    </thead>
    <tbody>{advances_body}</tbody>
  </table>

  <h2>Add EMI</h2>
  <form method=\"post\" action=\"/emi\">
    <div class=\"row\">
      <input name=\"name\" placeholder=\"EMI name (e.g. Bike Loan)\" required />
      <input name=\"lender\" placeholder=\"Lender\" required />
      <input name=\"amount\" placeholder=\"Amount\" type=\"number\" min=\"0\" step=\"0.01\" required />
      <input name=\"due_date\" type=\"date\" required />
      <input name=\"notes\" placeholder=\"Notes\" />
    </div>
    <button type=\"submit\">Save EMI</button>
  </form>

  <h2>Bill List</h2>
  <table>
    <thead>
      <tr><th>Provider</th><th>Account</th><th>Amount</th><th>Due date</th><th>Fetched at (UTC)</th></tr>
    </thead>
    <tbody>{bills_body}</tbody>
  </table>

  <h2>EMI List</h2>
  <table>
    <thead>
      <tr><th>Name</th><th>Lender</th><th>Amount</th><th>Due date</th><th>Notes</th></tr>
    </thead>
    <tbody>{emis_body}</tbody>
  </table>
</body>
</html>
"""


def make_handler(
    storage_path: Path, emi_storage_path: Path, cashflow_storage_path: Path, currency_symbol: str
):
    class BillsHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path not in ["/", "/index.html"]:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Not found")
                return

            page = render_bill_list_page(
                load_bills(storage_path),
                load_emis(emi_storage_path),
                load_cash_advances(cashflow_storage_path),
                currency_symbol=currency_symbol,
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self) -> None:  # noqa: N802
            content_length = int(self.headers.get("Content-Length", "0"))
            payload = self.rfile.read(content_length).decode("utf-8")
            form = parse_qs(payload)

            if self.path == "/emi":
                add_emi(
                    emi_storage_path,
                    EMI(
                        name=form.get("name", [""])[0],
                        lender=form.get("lender", [""])[0],
                        amount=float(form.get("amount", ["0"])[0]),
                        due_date=date.fromisoformat(form.get("due_date", [""])[0]),
                        notes=form.get("notes", [""])[0],
                    ),
                )
            elif self.path == "/cash-advance":
                add_cash_advance(
                    cashflow_storage_path,
                    CashAdvance(
                        card_name=form.get("card_name", [""])[0],
                        amount=float(form.get("amount", ["0"])[0]),
                        withdrawal_date=date.fromisoformat(
                            form.get("withdrawal_date", [""])[0]
                        ),
                        settled_date=date.fromisoformat(form.get("settled_date", [""])[0]),
                        apr_percent=float(form.get("apr_percent", ["42"])[0]),
                        fee_percent=float(form.get("fee_percent", ["0"])[0]),
                        fixed_fee=float(form.get("fixed_fee", ["0"])[0]),
                        notes=form.get("notes", [""])[0],
                    ),
                )
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Not found")
                return

            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, format: str, *args: Any) -> None:
            return

    return BillsHandler


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simple UI to display all fetched bills")
    parser.add_argument("--storage-path", default="data/bills.json")
    parser.add_argument("--emi-storage-path", default="data/emis.json")
    parser.add_argument("--cashflow-storage-path", default="data/cash_advances.json")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--currency", default="INR")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    storage_path = Path(args.storage_path)
    emi_storage_path = Path(args.emi_storage_path)
    cashflow_storage_path = Path(args.cashflow_storage_path)
    currency = str(args.currency).upper()
    currency_symbol = "₹" if currency == "INR" else currency
    server = HTTPServer(
        (args.host, args.port),
        make_handler(storage_path, emi_storage_path, cashflow_storage_path, currency_symbol),
    )
    print(f"Serving UI at http://{args.host}:{args.port} (base currency: {currency})")
    server.serve_forever()


if __name__ == "__main__":
    main()
