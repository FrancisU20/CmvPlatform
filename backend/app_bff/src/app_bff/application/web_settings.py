from dataclasses import dataclass


@dataclass(frozen=True)
class WebSettings:
    app_origin: str
    post_login_path: str
    mobile_client_id: str
