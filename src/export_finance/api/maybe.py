"""Client for the Maybe Finance self-hosted API.

Authentication: API Key via `X-Api-Key` header.
    Generate a key in Maybe Finance: Settings > API Key (must be read_write scope).

Base path: /api/v1

Endpoints used:
    GET  /api/v1/accounts      -- list accounts (paginated)
    POST /api/v1/transactions   -- create a single transaction
    GET  /api/v1/transactions   -- list transactions (paginated, filterable)
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from export_finance.models import Transaction, TransactionType


@dataclass
class SyncResult:
    """Summary of a sync operation."""

    total: int
    created: int
    failed: int
    errors: list[str]


class MaybeFinanceClient:
    """Sync transactions to a self-hosted Maybe Finance instance."""

    def __init__(self, base_url: str, api_key: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "X-Api-Key": api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=30.0,
        )

    # ------------------------------------------------------------------
    # Accounts
    # ------------------------------------------------------------------

    def list_accounts(self) -> list[dict]:
        """Fetch all accounts from Maybe Finance.

        Returns a flat list of account dicts, automatically paginating through
        all pages.
        """
        accounts: list[dict] = []
        page = 1

        while True:
            resp = self._client.get(
                "/api/v1/accounts",
                params={"page": page, "per_page": 100},
            )
            resp.raise_for_status()
            data = resp.json()

            accounts.extend(data.get("accounts", []))

            pagination = data.get("pagination", {})
            if page >= pagination.get("total_pages", 1):
                break
            page += 1

        return accounts

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------

    def create_transaction(self, account_id: str, txn: Transaction) -> dict:
        """Create a single transaction in Maybe Finance.

        Args:
            account_id: The Maybe Finance account UUID.
            txn: Normalized Transaction object.

        Returns:
            API response payload.
        """
        # Maybe uses "nature" to determine sign:
        #   income/inflow  -> stored as negative (money in)
        #   expense/outflow -> stored as positive (money out)
        # We send the absolute amount and let nature control the sign.
        if txn.type == TransactionType.INCOME or txn.amount > 0:
            nature = "income"
        else:
            nature = "expense"

        payload = {
            "transaction": {
                "account_id": account_id,
                "date": txn.date.isoformat(),
                "amount": str(abs(txn.amount)),
                "name": txn.description,
                "currency": txn.currency,
                "nature": nature,
            }
        }

        resp = self._client.post("/api/v1/transactions", json=payload)
        resp.raise_for_status()
        return resp.json()

    def sync_transactions(
        self,
        account_id: str,
        transactions: list[Transaction],
    ) -> SyncResult:
        """Push a list of transactions to a specific account, one by one.

        Args:
            account_id: The Maybe Finance account UUID.
            transactions: Normalized Transaction objects to upload.

        Returns:
            SyncResult with counts and any errors.
        """
        result = SyncResult(total=len(transactions), created=0, failed=0, errors=[])

        for i, txn in enumerate(transactions, 1):
            try:
                self.create_transaction(account_id, txn)
                result.created += 1
            except httpx.HTTPStatusError as e:
                result.failed += 1
                result.errors.append(
                    f"[{i}/{result.total}] {txn.date} {txn.description}: "
                    f"{e.response.status_code} {e.response.text}"
                )
            except httpx.HTTPError as e:
                result.failed += 1
                result.errors.append(
                    f"[{i}/{result.total}] {txn.date} {txn.description}: {e}"
                )

        return result

    def healthcheck(self) -> bool:
        """Return True if the Maybe instance is reachable and auth works."""
        try:
            resp = self._client.get(
                "/api/v1/accounts",
                params={"page": 1, "per_page": 1},
            )
            return resp.status_code == 200
        except httpx.HTTPError:
            return False

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> MaybeFinanceClient:
        return self

    def __exit__(self, *args) -> None:
        self.close()
