from dataclasses import dataclass


@dataclass(frozen=True)
class WebSettings:
    app_origin: str
    mobile_client_id: str
