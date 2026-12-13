from dataclasses import dataclass
from os import environ

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_id: int
    database_url: str

    yandex_id_client_id: str
    yandex_id_client_secret: str
    yandex_id_redirect_uri: str | None = None

    sentry_dsn: str | None = None
    rules_url: str = "https://telegra.ph/Usloviya-uchastiya-v-igre-Tajnyj-Santa-12-06"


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
    rules_url=environ.get(
        "RULES_URL",
        "https://telegra.ph/Usloviya-uchastiya-v-igre-Tajnyj-Santa-12-06",
    ),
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
