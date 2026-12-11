from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


def configure_logging() -> logging.Logger:
    """Configure redaction-safe structured logging without private user payloads."""
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    return logging.getLogger("fitconnect_mcp")


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str
    port: int
    store_mode: str
    database_url: str
    pairing_code_hmac_secret: str
    access_ttl_seconds: int
    refresh_ttl_seconds: int
    code_ttl_seconds: int

    @property
    def resource_url(self) -> str:
        return f"{self.base_url}/mcp"

    @classmethod
    def from_env(cls) -> Settings:
        base_url = os.environ.get("BASE_URL", "http://127.0.0.1:8000").strip().rstrip("/")
        parsed = urlparse(base_url)
        is_local = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        if parsed.scheme != "https" and not is_local:
            raise ValueError("BASE_URL must use https:// outside local loopback hosts")
        if not parsed.netloc:
            raise ValueError("BASE_URL must include a valid host")

        port = int(os.environ.get("PORT", "8000"))
        store_mode = os.environ.get("STORE_MODE", "memory").strip().lower()
        if store_mode not in {"memory", "postgres"}:
            raise ValueError("STORE_MODE must be 'memory' or 'postgres'")

        database_url = os.environ.get("DATABASE_URL", "").strip()
        if store_mode == "postgres" and not database_url:
            raise ValueError("DATABASE_URL is required when STORE_MODE=postgres")

        pairing_secret = os.environ.get("PAIRING_CODE_HMAC_SECRET", "").strip()
        if not pairing_secret:
            if store_mode == "postgres":
                raise ValueError("PAIRING_CODE_HMAC_SECRET is required when STORE_MODE=postgres")
            pairing_secret = "dev-pairing-secret-change-in-prod"

        return cls(
            base_url=base_url,
            port=port,
            store_mode=store_mode,
            database_url=database_url,
            pairing_code_hmac_secret=pairing_secret,
            access_ttl_seconds=int(os.environ.get("ACCESS_TTL_SECONDS", "3600")),
            refresh_ttl_seconds=int(os.environ.get("REFRESH_TTL_SECONDS", str(30 * 24 * 3600))),
            code_ttl_seconds=int(os.environ.get("CODE_TTL_SECONDS", "300")),
        )
