import io
import json
import urllib.parse
import uuid
from dataclasses import dataclass

from app_bff.adapters.aes_gcm_value_sealer import AesGcmValueSealer
from app_bff.adapters.dynamodb_attempt_limiter import DynamoDbAttemptLimiter
from app_bff.adapters.dynamodb_login_transaction_repository import DynamoDbLoginTransactionRepository
from app_bff.adapters.dynamodb_revocation_repository import DynamoDbRevocationRepository
from app_bff.adapters.dynamodb_session_repository import DynamoDbSessionRepository
from app_bff.adapters.hmac_csrf_signer import HmacCsrfSigner
from app_bff.adapters.key_ring import KeyRing
from app_bff.adapters.lambda_module_client import LambdaModuleClient
from app_bff.adapters.token_secret_source import TokenSecretSource
from app_bff.application.complete_web_login import CompleteWebLogin, CompleteWebLoginDependencies
from app_bff.application.get_web_session import GetWebSession
from app_bff.application.invoke_tenant_operation import InvokeTenantOperation
from app_bff.application.logout_web import LogoutWeb
from app_bff.application.mobile_authenticator import MobileAuthenticator
from app_bff.application.resolve_request_context import ResolveRequestContext
from app_bff.application.revoke_account_sessions import RevokeAccountSessions
from app_bff.application.revoke_all_web_sessions import RevokeAllWebSessions
from app_bff.application.start_web_login import StartWebLogin
from app_bff.application.web_caller import WebCaller
from app_bff.application.web_mutation_guard import WebMutationGuard
from app_bff.application.web_session_authenticator import WebSessionAuthenticator
from app_bff.application.web_settings import WebSettings
from app_bff.domain.module_name import ModuleName
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.http_app import build_http_app
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.utilities.typing import LambdaContext
from mypy_boto3_dynamodb.client import DynamoDBClient
from observability.structured_logger import StructuredLogger

from app_bff_doubles.fake_id_token_verifier import FakeIdTokenVerifier
from app_bff_doubles.fake_identity_provider import FakeIdentityProvider
from app_bff_doubles.module_world import ORGANIZATIONS_FUNCTION, PEOPLE_FUNCTION, ModuleWorld, build_module_world
from app_bff_doubles.mutable_clock import MutableClock

APP_ORIGIN = "https://cmv-dev-app.cmvplatform.example"
MOBILE_CLIENT_ID = "synthetic-mobile-client"
ACCOUNT_ID = "6f1b8d0e-0000-4000-8000-000000000031"
KEY_RING = KeyRing("k1", {"k1": b"s" * 32})

type HttpResult = dict[str, object]


def gateway_route_key(path: str) -> str:
    prefix = path.split("/")[1]
    return f"ANY /{prefix}/{{proxy+}}"


@dataclass
class BffHarness:
    app: APIGatewayHttpResolver
    sessions: DynamoDbSessionRepository
    identity: FakeIdentityProvider
    verifier: FakeIdTokenVerifier
    clock: MutableClock
    log: io.StringIO
    authenticator: WebSessionAuthenticator
    modules: ModuleWorld

    def call(self, method: str, path: str, **parts: object) -> HttpResult:
        query = parts.get("query", {})
        claims = parts.get("claims")
        event = {
            "version": "2.0",
            "routeKey": gateway_route_key(path),
            "rawPath": path,
            "rawQueryString": urllib.parse.urlencode(query) if isinstance(query, dict) else "",
            "queryStringParameters": query or None,
            "cookies": parts.get("cookies") or None,
            "headers": parts.get("headers", {}),
            "body": parts.get("body"),
            "isBase64Encoded": False,
            "requestContext": {
                "requestId": "synthetic-apigw-1",
                "stage": "$default",
                "routeKey": gateway_route_key(path),
                "http": {"method": method, "path": path, "sourceIp": "192.0.2.1", "protocol": "HTTP/1.1"},
                **({"authorizer": {"jwt": {"claims": claims, "scopes": None}}} if claims else {}),
            },
        }
        return self.app.resolve(event, LambdaContext())

    def login(self, code: str = "code-1") -> str:
        started = self.call("GET", "/auth/login")
        state = urllib.parse.parse_qs(urllib.parse.urlparse(header(started, "Location")).query)["state"][0]
        binder = cookie_value(started, "__Host-cmv_login")
        completed = self.call(
            "GET", "/auth/callback", query={"code": code, "state": state}, cookies=[f"__Host-cmv_login={binder}"]
        )
        return cookie_value(completed, "__Host-cmv_session")

    def csrf(self, session_secret: str) -> str:
        found = self.call("GET", "/web/session", cookies=[f"__Host-cmv_session={session_secret}"])
        return str(json.loads(str(found["body"]))["csrfToken"])


def header(result: HttpResult, name: str) -> str:
    headers = result["headers"]
    return str(headers[name]) if isinstance(headers, dict) else ""


def set_cookies(result: HttpResult) -> list[str]:
    cookies = result.get("cookies")
    return [str(cookie) for cookie in cookies] if isinstance(cookies, list) else []


def cookie_value(result: HttpResult, name: str) -> str:
    prefix = f"{name}="
    return next(cookie for cookie in set_cookies(result) if cookie.startswith(prefix)).split(";")[0][len(prefix) :]


def build_harness(dynamodb: DynamoDBClient, table_name: str, clock: MutableClock) -> BffHarness:
    identity = FakeIdentityProvider(clock)
    verifier = FakeIdTokenVerifier(identity, ACCOUNT_ID)
    web = WebSettings(APP_ORIGIN, "/", MOBILE_CLIENT_ID)
    sealer = AesGcmValueSealer(KEY_RING)
    signer = HmacCsrfSigner(KEY_RING)
    sessions = DynamoDbSessionRepository(dynamodb, table_name)
    transactions = DynamoDbLoginTransactionRepository(dynamodb, table_name)
    revocations = DynamoDbRevocationRepository(dynamodb, table_name)
    authenticator = WebSessionAuthenticator(sessions, revocations, identity, sealer, clock)
    guard = WebMutationGuard(signer, web)
    revoke = RevokeAccountSessions(revocations, identity, clock)
    secrets = TokenSecretSource()
    world = build_module_world(dynamodb, clock)
    modules = LambdaModuleClient(
        world.client, {ModuleName.ORGANIZATIONS: ORGANIZATIONS_FUNCTION, ModuleName.PEOPLE: PEOPLE_FUNCTION}
    )
    resolver = ResolveRequestContext(modules)
    services = BffServices(
        start_login=StartWebLogin(transactions, identity, sealer, secrets, clock),
        complete_login=CompleteWebLogin(
            CompleteWebLoginDependencies(transactions, sessions, identity, verifier, sealer, secrets, clock, web)
        ),
        get_web_session=GetWebSession(authenticator, signer),
        logout_web=LogoutWeb(authenticator, guard, sessions, identity),
        revoke_all_web=RevokeAllWebSessions(authenticator, guard, sessions, revoke),
        mobile_authenticator=MobileAuthenticator(revocations, web, clock),
        revoke_account=revoke,
        web_caller=WebCaller(authenticator, guard),
        resolve_context=resolver,
        tenant_operations=InvokeTenantOperation(modules, resolver, DynamoDbAttemptLimiter(dynamodb, table_name), clock),
    )
    log = io.StringIO()
    app = build_http_app(services, StructuredLogger(f"app-bff-{uuid.uuid4()}", "test", log))
    return BffHarness(app, sessions, identity, verifier, clock, log, authenticator, world)
