"""CLI entry point for export-finance."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from export_finance.config import Config
from export_finance.parsers import parse_fubon_xls, parse_wise_csv
from export_finance.api import MaybeFinanceClient
from export_finance.models import Transaction


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="export-finance",
        description=(
            "Parse bank exports (Taipei Fubon .xls, Wise .csv) and sync "
            "transactions to a self-hosted Maybe Finance instance."
        ),
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ---- parse: just parse and print, no upload ----
    parse_cmd = sub.add_parser("parse", help="Parse an export file and print transactions")
    parse_cmd.add_argument(
        "source",
        choices=["fubon", "wise"],
        help="Which bank/service the file is from",
    )
    parse_cmd.add_argument("file", type=Path, help="Path to the export file (.xls for fubon, .csv for wise)")

    # ---- sync: parse + upload to Maybe Finance ----
    sync_cmd = sub.add_parser("sync", help="Parse an export file and sync to Maybe Finance")
    sync_cmd.add_argument(
        "source",
        choices=["fubon", "wise"],
        help="Which bank/service the file is from",
    )
    sync_cmd.add_argument("file", type=Path, help="Path to the export file (.xls for fubon, .csv for wise)")
    sync_cmd.add_argument(
        "--account-id",
        required=False,
        default=None,
        help=(
            "Maybe Finance account ID to sync into. "
            "For fubon, defaults to FUBON_ACCOUNT_ID from .env if set."
        ),
    )

    # ---- accounts: list Maybe Finance accounts ----
    sub.add_parser("accounts", help="List accounts from Maybe Finance")

    return parser


def _parse_file(source: str, filepath: Path) -> list[Transaction]:
    """Dispatch to the right parser based on source."""
    if not filepath.exists():
        print(f"Error: file not found: {filepath}", file=sys.stderr)
        sys.exit(1)

    if source == "fubon":
        return parse_fubon_xls(filepath)
    elif source == "wise":
        return parse_wise_csv(filepath)
    else:
        print(f"Unknown source: {source}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "parse":
        transactions = _parse_file(args.source, args.file)
        print(f"Parsed {len(transactions)} transactions from {args.source}:\n")
        for txn in transactions:
            print(f"  {txn.date}  {txn.amount:>12} {txn.currency}  {txn.description}")

    elif args.command == "sync":
        config = Config.from_env()
        transactions = _parse_file(args.source, args.file)

        # Resolve account ID: CLI flag > source-specific default from config
        account_id = args.account_id
        if not account_id and args.source == "fubon":
            account_id = config.fubon_account_id
        if not account_id:
            print(
                "Error: --account-id is required (or set FUBON_ACCOUNT_ID in .env for fubon).",
                file=sys.stderr,
            )
            sys.exit(1)

        if not transactions:
            print("No transactions found. Nothing to sync.")
            return

        print(f"Parsed {len(transactions)} transactions. Syncing to Maybe Finance...")

        with MaybeFinanceClient(config.maybe_base_url, config.maybe_api_key) as client:
            if not client.healthcheck():
                print(
                    "Error: Cannot connect to Maybe Finance. "
                    "Check MAYBE_BASE_URL and MAYBE_API_KEY.",
                    file=sys.stderr,
                )
                sys.exit(1)

            result = client.sync_transactions(account_id, transactions)

            print(f"\nSync complete: {result.created}/{result.total} created")
            if result.failed:
                print(f"  {result.failed} failed:")
                for err in result.errors:
                    print(f"    {err}")

    elif args.command == "accounts":
        config = Config.from_env()
        with MaybeFinanceClient(config.maybe_base_url, config.maybe_api_key) as client:
            accounts = client.list_accounts()
            if not accounts:
                print("No accounts found.")
                return
            print("Accounts:")
            for acc in accounts:
                print(
                    f"  {acc.get('id', '?'):36}  "
                    f"{acc.get('name', 'unnamed'):20}  "
                    f"{acc.get('balance', '?'):>12}  "
                    f"{acc.get('currency', '')}"
                )


if __name__ == "__main__":
    main()
