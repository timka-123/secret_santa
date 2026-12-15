from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from os import environ

from dotenv import load_dotenv

load_dotenv()

MOSCOW_TZ = timezone(timedelta(hours=3))
DEFAULT_REGISTRATION_DEADLINE = "2026-12-18T23:59:59+03:00"
DEFAULT_REGISTRATION_DEADLINE_TEXT = "18 декабря"
DEFAULT_GIFT_DEADLINE_TEXT = "29 декабря"
DEFAULT_BUDGET_TEXT = "500–700 ₽"


def _parse_deadline(raw: str) -> datetime:
    parsed = datetime.fromisoformat(raw.strip())
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=MOSCOW_TZ)
    return parsed


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_id: int
    database_url: str

    yandex_id_client_id: str
    yandex_id_client_secret: str
    yandex_id_redirect_uri: str | None = None

    sentry_dsn: str | None = None
    rules_url: str | None = None

    registration_deadline: datetime = _parse_deadline(DEFAULT_REGISTRATION_DEADLINE)
    registration_deadline_text: str = DEFAULT_REGISTRATION_DEADLINE_TEXT
    gift_deadline_text: str = DEFAULT_GIFT_DEADLINE_TEXT
    budget_text: str = DEFAULT_BUDGET_TEXT

    def is_registration_open(self, now: datetime | None = None) -> bool:
        current_time = now or datetime.now(MOSCOW_TZ)
        return current_time <= self.registration_deadline


config = Config(
    bot_token=environ.get("BOT_TOKEN", ""),
    admin_id=int(environ.get("ADMIN_ID", "0")),
    database_url=environ.get(
        "DATABASE_URL",
        "postgres://secret_santa:secret_santa@localhost:5433/secret_santa",
    ),
    yandex_id_client_id=environ.get("YANDEX_OAUTH_ID_CLIENT_ID", ""),
    yandex_id_client_secret=environ.get("YANDEX_OAUTH_ID_CLIENT_SECRET", ""),
    yandex_id_redirect_uri=environ.get("YANDEX_OAUTH_REDIRECT_URI") or None,
    sentry_dsn=environ.get("SENTRY_DSN") or None,
    rules_url=environ.get("RULES_URL") or None,
    registration_deadline=_parse_deadline(
        environ.get("REGISTRATION_DEADLINE", DEFAULT_REGISTRATION_DEADLINE)
    ),
    registration_deadline_text=environ.get(
        "REGISTRATION_DEADLINE_TEXT",
        DEFAULT_REGISTRATION_DEADLINE_TEXT,
    ),
    gift_deadline_text=environ.get(
        "GIFT_DEADLINE_TEXT",
        DEFAULT_GIFT_DEADLINE_TEXT,
    ),
    budget_text=environ.get("BUDGET_TEXT", DEFAULT_BUDGET_TEXT),
)


tortoise_config = {
    "connections": {"default": config.database_url},
    "apps": {
        "models": {
            "models": ["database.models", "aerich.models"],
            "default_connection": "default",
        }
    },
}
