"""Parser for Taipei Fubon Bank .xls exports.

The exported .xls contains metadata rows at the top:
    Row 0: Page title
    Row 1: Search parameters description
    Row 2: Account number & branch
    Row 3: Query type
    Row 4: Date range
    Row 5: "Search Result"
    Row 6: Column headers
    Row 7+: Transaction data

All cell values are strings (including amounts with commas like "1,000.00").

Columns:
    Entry Date, Transaction Time, Description, Withdrawal, Deposit,
    Current Balance, Note
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import xlrd

from export_finance.models import Transaction, TransactionType

# Header row index (0-based) where column names live
_HEADER_ROW = 6

# Fubon description keywords that indicate a transfer rather than income/expense.
_TRANSFER_KEYWORDS_WITHDRAWAL = {"行動跨轉", "行動自轉", "ＣＤ提款"}
_TRANSFER_KEYWORDS_DEPOSIT = {"ＣＤ轉收"}


def parse_fubon_xls(filepath: str | Path) -> list[Transaction]:
    """Parse a Taipei Fubon Bank .xls export and return normalized transactions.

    Args:
        filepath: Path to the Fubon .xls file.

    Returns:
        List of Transaction objects.
    """
    filepath = Path(filepath)
    workbook = xlrd.open_workbook(str(filepath))
    sheet = workbook.sheet_by_index(0)

    if sheet.nrows <= _HEADER_ROW + 1:
        return []

    # Read header row and build column index map
    headers = [str(sheet.cell_value(_HEADER_ROW, col)).strip() for col in range(sheet.ncols)]
    col_idx = {name: i for i, name in enumerate(headers) if name}

    # Validate expected columns exist
    required = {"Entry Date", "Description", "Withdrawal", "Deposit"}
    missing = required - set(col_idx.keys())
    if missing:
        raise ValueError(
            f"Missing expected columns in Fubon export: {missing}. "
            f"Found columns: {headers}"
        )

    transactions: list[Transaction] = []

    for row_num in range(_HEADER_ROW + 1, sheet.nrows):
        raw = {h: sheet.cell_value(row_num, col_idx[h]) for h in col_idx}

        raw_date = str(raw.get("Entry Date", "")).strip()
        description = str(raw.get("Description", "")).strip()
        note = str(raw.get("Note", "")).strip()
        withdrawal_str = str(raw.get("Withdrawal", "")).strip().replace(",", "")
        deposit_str = str(raw.get("Deposit", "")).strip().replace(",", "")

        if not raw_date:
            continue

        txn_date = _parse_date(raw_date)
        if txn_date is None:
            continue

        wd_val = Decimal(withdrawal_str) if withdrawal_str else Decimal(0)
        dep_val = Decimal(deposit_str) if deposit_str else Decimal(0)

        if dep_val > 0:
            amount = dep_val
            txn_type = (
                TransactionType.TRANSFER
                if description in _TRANSFER_KEYWORDS_DEPOSIT
                else TransactionType.INCOME
            )
        elif wd_val > 0:
            amount = -wd_val
            txn_type = (
                TransactionType.TRANSFER
                if description in _TRANSFER_KEYWORDS_WITHDRAWAL
                else TransactionType.EXPENSE
            )
        else:
            continue

        full_description = description
        if note:
            full_description = f"{description} - {note}"

        transactions.append(
            Transaction(
                date=txn_date,
                amount=amount,
                currency="TWD",
                description=full_description,
                type=txn_type,
                source="fubon",
                raw=raw,
            )
        )

    return transactions


def _parse_date(raw: str) -> date | None:
    """Parse a Fubon date string.

    The export uses YYYY/MM/DD strings (e.g. "2026/01/27").
    Also handles ROC calendar (民國) like 114/03/04 as a fallback.
    """
    if not raw:
        return None

    for fmt in ("%Y/%m/%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue

    # ROC year format: YYY/MM/DD (year <= 3 digits)
    parts = raw.split("/")
    if len(parts) == 3 and len(parts[0]) <= 3:
        try:
            roc_year = int(parts[0])
            return date(roc_year + 1911, int(parts[1]), int(parts[2]))
        except ValueError:
            pass

    return None
