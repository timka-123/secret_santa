from dataclasses import dataclass
from os import environ

from dotenv import load_dotenv


@dataclass
class Config:
    bot_token: str
    admin_id: int
    database_url: str


load_dotenv()

config = Config(
    bot_token=environ["BOT_TOKEN"],
    admin_id=int(environ["ADMIN_ID"]),
    database_url=environ["DATABASE_URL"],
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
