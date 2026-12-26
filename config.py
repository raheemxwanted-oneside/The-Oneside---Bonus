"""Settings loaded from environment / .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    token: str
    prefix: str
    database_path: str
    timezone: ZoneInfo
    week_start_hour: int
    default_price: int
    log_level: str
    owner_ids: frozenset[int] = frozenset()


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    if not raw.isdigit():
        raise SystemExit(f"{name} must be a number (got '{raw}').")
    return int(raw)


def load_config() -> Config:
    load_dotenv()
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token or token == "put-your-token-here":
        raise SystemExit("DISCORD_TOKEN is missing. Copy .env.example to .env and fill it in.")
    tz_name = os.getenv("TIMEZONE", "Asia/Kolkata").strip()
    try:
        tz = ZoneInfo(tz_name)
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"Invalid TIMEZONE '{tz_name}': {exc}") from exc
    owner_ids: set[int] = set()
    for part in os.getenv("BOT_OWNER_ID", "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if not part.isdigit():
            raise SystemExit(f"BOT_OWNER_ID must be your numeric Discord user ID (got '{part}').")
        owner_ids.add(int(part))
    return Config(
        token=token,
        prefix=os.getenv("PREFIX", "??"),
        database_path=os.getenv("DATABASE_PATH", "data/killbot.db"),
        timezone=tz,
        week_start_hour=int(os.getenv("WEEK_START_HOUR", "8")),
        default_price=int(os.getenv("DEFAULT_PRICE", "50000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        owner_ids=frozenset(owner_ids),
    )
