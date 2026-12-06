import boto3
from jwt import PyJWKClient

from app_bff.adapters.aes_gcm_value_sealer import AesGcmValueSealer
from app_bff.adapters.cognito_identity_provider import CognitoIdentityProvider
from app_bff.adapters.cognito_settings import CognitoSettings
from app_bff.adapters.dynamodb_attempt_limiter import DynamoDbAttemptLimiter
from app_bff.adapters.dynamodb_login_transaction_repository import DynamoDbLoginTransactionRepository
from app_bff.adapters.dynamodb_revocation_repository import DynamoDbRevocationRepository
from app_bff.adapters.dynamodb_session_repository import DynamoDbSessionRepository
from app_bff.adapters.hmac_csrf_signer import HmacCsrfSigner
from app_bff.adapters.jwks_id_token_verifier import JwksIdTokenVerifier
from app_bff.adapters.lambda_module_client import LambdaModuleClient
from app_bff.adapters.ssm_key_ring_source import load_key_ring
from app_bff.adapters.system_clock import SystemClock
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
from app_bff.entrypoints.bff_settings import BffSettings


def build_services(settings: BffSettings) -> BffServices:
    dynamodb = boto3.client("dynamodb", region_name=settings.region)
    key_ring = load_key_ring(boto3.client("ssm", region_name=settings.region), settings.session_keys_parameter)
    cognito = CognitoSettings(
        settings.region, settings.user_pool_id, settings.web_client_id, settings.cognito_domain, settings.app_origin
    )
    web = WebSettings(settings.app_origin, settings.post_login_path, settings.mobile_client_id)
    clock = SystemClock()
    sealer = AesGcmValueSealer(key_ring)
    signer = HmacCsrfSigner(key_ring)
    sessions = DynamoDbSessionRepository(dynamodb, settings.table_name)
    transactions = DynamoDbLoginTransactionRepository(dynamodb, settings.table_name)
    revocations = DynamoDbRevocationRepository(dynamodb, settings.table_name)
    identity = CognitoIdentityProvider(cognito, boto3.client("cognito-idp", region_name=settings.region), clock)
    verifier = JwksIdTokenVerifier(
        PyJWKClient(f"{cognito.issuer}/.well-known/jwks.json"), cognito.issuer, settings.web_client_id
    )
    authenticator = WebSessionAuthenticator(sessions, revocations, identity, sealer, clock)
    guard = WebMutationGuard(signer, web)
    revoke = RevokeAccountSessions(revocations, identity, clock)
    secrets = TokenSecretSource()
    modules = LambdaModuleClient(
        boto3.client("lambda", region_name=settings.region),
        {ModuleName.ORGANIZATIONS: settings.organizations_function, ModuleName.PEOPLE: settings.people_function},
    )
    resolver = ResolveRequestContext(modules)
    limiter = DynamoDbAttemptLimiter(dynamodb, settings.table_name)
    return BffServices(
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
        tenant_operations=InvokeTenantOperation(modules, resolver, limiter, clock),
    )
