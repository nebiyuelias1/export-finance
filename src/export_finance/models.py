"""Unified transaction data models used across all parsers and the Maybe Finance API."""

from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class Transaction(BaseModel):
    """Normalized transaction that all parsers produce and the Maybe API consumes."""

    date: date
    amount: Decimal = Field(description="Positive for income, negative for expenses")
    currency: str = Field(description="ISO 4217 currency code, e.g. TWD, USD, EUR")
    description: str
    type: TransactionType
    source: str = Field(description="Origin bank/service, e.g. 'fubon' or 'wise'")
    raw: dict = Field(
        default_factory=dict,
        description="Original row data preserved for debugging",
    )
