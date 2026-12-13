from base64 import b64encode
from dataclasses import dataclass

from aiohttp import ClientError, ClientSession, ClientTimeout

from config import config

ALLOWED_EMAIL_DOMAIN = "@phystech.edu"
YANDEX_TOKEN_URL = "https://oauth.yandex.ru/token"
YANDEX_USER_INFO_URL = "https://login.yandex.ru/info"
REQUEST_TIMEOUT = ClientTimeout(total=15)


class YandexIdException(Exception):
    ...


@dataclass(frozen=True)
class YandexIdUserInfo:
    email: str
    first_name: str
    last_name: str = ""


def _build_basic_auth_header(client_id: str, client_secret: str) -> str:
    credentials = f"{client_id}:{client_secret}".encode("utf-8")
    encoded = b64encode(credentials).decode("ascii")
    return f"Basic {encoded}"


def _extract_phystech_email(data: dict) -> str | None:
    candidates: list[str] = []

    default_email = data.get("default_email")
    if isinstance(default_email, str):
        candidates.append(default_email)

    emails = data.get("emails")
    if isinstance(emails, list):
        candidates.extend(e for e in emails if isinstance(e, str))

    for email in candidates:
        normalized = email.strip().lower()
        if normalized.endswith(ALLOWED_EMAIL_DOMAIN) and len(normalized) > len(ALLOWED_EMAIL_DOMAIN):
            return normalized

    return None


async def exchange_code_to_oauth_token(code: str) -> str:
    headers = {
        "Authorization": _build_basic_auth_header(
            config.yandex_id_client_id,
            config.yandex_id_client_secret,
        ),
        "Content-Type": "application/x-www-form-urlencoded",
    }
    payload = {
        "grant_type": "authorization_code",
        "code": code,
    }
    if config.yandex_id_redirect_uri:
        payload["redirect_uri"] = config.yandex_id_redirect_uri

    try:
        async with ClientSession(headers=headers, timeout=REQUEST_TIMEOUT) as session:
            async with session.post(YANDEX_TOKEN_URL, data=payload) as response:
                data = await response.json(content_type=None)
                if response.status != 200:
                    error_desc = data.get("error_description") or data.get("error") or str(data)
                    raise YandexIdException(
                        f"code->token exchange error ({response.status}): {error_desc}"
                    )
    except ClientError as exc:
        raise YandexIdException(f"network error: {exc}. try again") from exc

    access_token = data.get("access_token")
    if not access_token:
        raise YandexIdException(f"cannot receive access_token: {data}")

    return access_token


async def get_user_info(token: str) -> YandexIdUserInfo:
    headers = {"Authorization": f"OAuth {token}"}

    try:
        async with ClientSession(headers=headers, timeout=REQUEST_TIMEOUT) as session:
            async with session.get(YANDEX_USER_INFO_URL, params={"format": "json"}) as response:
                data = await response.json(content_type=None)
                if response.status != 200:
                    raise YandexIdException(
                        f"/info get error ({response.status}): {data}"
                    )
    except ClientError as exc:
        raise YandexIdException(f"network error: {exc}. try again") from exc

    phystech_email = _extract_phystech_email(data)
    if not phystech_email:
        raise YandexIdException(
            "this account has not phystech email"
        )

    first_name = (
        data.get("first_name")
        or data.get("real_name")
        or data.get("display_name")
        or data.get("login")
    )
    if not first_name:
        raise YandexIdException("cannot fetch first_name")

    last_name = data.get("last_name") or ""

    return YandexIdUserInfo(
        email=phystech_email,
        first_name=str(first_name).strip(),
        last_name=str(last_name).strip(),
    )
