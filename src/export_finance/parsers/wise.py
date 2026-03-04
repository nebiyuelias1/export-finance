"""Parser for Wise (formerly TransferWise) CSV exports.

Wise statement exports typically have columns:
    TransferWise ID, Date, Amount, Currency, Description,
    Payment Reference, Running Balance, Exchange From, Exchange To, ...

TODO: Verify column names against your actual Wise export.
"""

import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from export_finance.models import Transaction, TransactionType


def parse_wise_csv(filepath: str | Path) -> list[Transaction]:
    """Parse a Wise CSV export and return normalized transactions.

    Args:
        filepath: Path to the Wise CSV file.

    Returns:
        List of Transaction objects.
    """
    filepath = Path(filepath)
    transactions: list[Transaction] = []

    with filepath.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            # ------------------------------------------------------------------
            # TODO: Adjust column names to match your Wise export.
            # Common Wise statement columns:
            #   "TransferWise ID", "Date", "Amount", "Currency",
            #   "Description", "Payment Reference", "Running Balance"
            # ------------------------------------------------------------------
            raw_date = row.get("Date", "").strip()
            amount_str = row.get("Amount", "").strip().replace(",", "")
            currency = row.get("Currency", "").strip()
            description = row.get("Description", "").strip()

            if not raw_date or not amount_str:
                continue

            txn_date = _parse_date(raw_date)
            amount = Decimal(amount_str)

            if amount > 0:
                txn_type = TransactionType.INCOME
            else:
                txn_type = TransactionType.EXPENSE

            transactions.append(
                Transaction(
                    date=txn_date,
                    amount=amount,
                    currency=currency or "USD",
                    description=description,
                    type=txn_type,
                    source="wise",
                    raw=dict(row),
                )
            )

    return transactions


def _parse_date(raw: str) -> date:
    """Parse Wise date formats.

    Wise typically uses DD-MM-YYYY or YYYY-MM-DD.
    """
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue

    raise ValueError(f"Unable to parse Wise date: {raw!r}")
