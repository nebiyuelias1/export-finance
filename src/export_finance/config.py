"""Configuration management -- loads settings from .env or environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root (or wherever the user runs the tool)
load_dotenv()


@dataclass
class Config:
    """Application configuration."""

    maybe_base_url: str
    maybe_api_key: str
    fubon_account_id: str | None = None

    @classmethod
    def from_env(cls) -> Config:
        """Build config from environment variables.

        Required env vars:
            MAYBE_BASE_URL  -- e.g. https://finance.netale.et
            MAYBE_API_KEY   -- API key / token for Maybe Finance

        Optional env vars:
            FUBON_ACCOUNT_ID -- Default Maybe Finance account ID for Fubon syncs
        """
        base_url = os.environ.get("MAYBE_BASE_URL", "")
        api_key = os.environ.get("MAYBE_API_KEY", "")
        fubon_account_id = os.environ.get("FUBON_ACCOUNT_ID", "") or None

        if not base_url:
            raise EnvironmentError(
                "MAYBE_BASE_URL is not set. "
                "Export it or add it to a .env file."
            )
        if not api_key:
            raise EnvironmentError(
                "MAYBE_API_KEY is not set. "
                "Export it or add it to a .env file."
            )

        return cls(
            maybe_base_url=base_url,
            maybe_api_key=api_key,
            fubon_account_id=fubon_account_id,
        )
