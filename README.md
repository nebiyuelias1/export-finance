# export-finance

CLI tool to import bank transactions into my self-hosted [Maybe Finance](https://github.com/maybe-finance/maybe) instance at [finance.netale.et](https://finance.netale.et).

Parses exports from Taipei Fubon Bank (.xls) and Wise (.csv) and syncs them to Maybe Finance via its API.

## Setup

Requires Python 3.11+.

```sh
# Clone and install
git clone <repo-url>
cd export-finance
python -m venv .venv
.venv/bin/pip install -e .
```

Copy `.env.example` to `.env` and fill in your values:

```sh
cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `MAYBE_BASE_URL` | Yes | URL of your Maybe Finance instance |
| `MAYBE_API_KEY` | Yes | API key with `read_write` scope (Settings > API Key in Maybe Finance) |
| `FUBON_ACCOUNT_ID` | No | Default Maybe Finance account ID for Fubon syncs (run `accounts` to find it) |

## Usage

### List accounts

Show all accounts from your Maybe Finance instance:

```sh
export-finance accounts
```

Use this to find the account ID you need for syncing.

### Parse a bank export (dry run)

Parse and print transactions without uploading:

```sh
# Taipei Fubon Bank (.xls)
export-finance parse fubon export.xls

# Wise (.csv)
export-finance parse wise transactions.csv
```

### Sync transactions to Maybe Finance

Parse a bank export and upload transactions to Maybe Finance:

```sh
# Fubon -- uses FUBON_ACCOUNT_ID from .env by default
export-finance sync fubon export.xls

# Fubon -- with explicit account ID
export-finance sync fubon export.xls --account-id <account-uuid>

# Wise -- account ID is required
export-finance sync wise transactions.csv --account-id <account-uuid>
```

## Supported formats

| Source | File type | Command |
|---|---|---|
| Taipei Fubon Bank | `.xls` (Excel 97-2003) | `fubon` |
| Wise (TransferWise) | `.csv` | `wise` |
