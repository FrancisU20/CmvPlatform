from dataclasses import dataclass


@dataclass(frozen=True)
class CognitoSettings:
    region: str
    user_pool_id: str
    web_client_id: str
    domain: str
    app_origin: str

    @property
    def issuer(self) -> str:
        return f"https://cognito-idp.{self.region}.amazonaws.com/{self.user_pool_id}"

    @property
    def redirect_uri(self) -> str:
        return f"{self.app_origin}/auth/callback"
