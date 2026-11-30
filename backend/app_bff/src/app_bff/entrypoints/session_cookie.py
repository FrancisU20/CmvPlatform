from typing import Final

from aws_lambda_powertools.shared.cookies import Cookie, SameSite

from app_bff.domain.session_policy import LOGIN_TRANSACTION_SECONDS

SESSION_COOKIE: Final = "__Host-cmv_session"
LOGIN_BINDER_COOKIE: Final = "__Host-cmv_login"
ROOT_PATH: Final = "/"


def host_cookie(name: str, value: str, max_age: int) -> Cookie:
    return Cookie(
        name=name,
        value=value,
        path=ROOT_PATH,
        secure=True,
        http_only=True,
        max_age=max_age,
        same_site=SameSite.LAX_MODE,
    )


def session_cookie(secret: str, max_age: int) -> Cookie:
    return host_cookie(SESSION_COOKIE, secret, max_age)


def login_binder_cookie(binder: str) -> Cookie:
    return host_cookie(LOGIN_BINDER_COOKIE, binder, LOGIN_TRANSACTION_SECONDS)


def expired_cookie(name: str) -> Cookie:
    return host_cookie(name, "", 0)


def read_cookie(cookies: list[str] | None, name: str) -> str | None:
    pairs = (cookie.strip().partition("=") for cookie in cookies or [])
    return next((value for key, _, value in pairs if key == name and value), None)
