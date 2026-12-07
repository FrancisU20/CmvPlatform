import hmac

import boto3
from jwt import PyJWKClient

from app_bff.adapters.aes_gcm_value_sealer import AesGcmValueSealer
from app_bff.adapters.cognito_member_client import CognitoMemberClient
from app_bff.adapters.dynamodb_attempt_limiter import DynamoDbAttemptLimiter
from app_bff.adapters.dynamodb_revocation_repository import DynamoDbRevocationRepository
from app_bff.adapters.dynamodb_session_repository import DynamoDbSessionRepository
from app_bff.adapters.hmac_csrf_signer import HmacCsrfSigner
from app_bff.adapters.jwks_access_token_verifier import JwksAccessTokenVerifier
from app_bff.adapters.jwks_id_token_verifier import JwksIdTokenVerifier
from app_bff.adapters.key_purpose import KeyPurpose
from app_bff.adapters.lambda_module_client import LambdaModuleClient
from app_bff.adapters.ssm_key_ring_source import load_key_ring
from app_bff.adapters.system_clock import SystemClock
from app_bff.adapters.token_secret_source import TokenSecretSource
from app_bff.application.get_web_session import GetWebSession
from app_bff.application.identity_attempt_guard import IdentityAttemptGuard
from app_bff.application.invoke_tenant_operation import InvokeTenantOperation
from app_bff.application.logout_web import LogoutWeb
from app_bff.application.member_authentication import MemberAuthentication
from app_bff.application.mobile_authenticator import MobileAuthenticator
from app_bff.application.mobile_identity_sessions import MobileIdentitySessions
from app_bff.application.mobile_session_dependencies import MobileSessionDependencies
from app_bff.application.open_web_identity_session import OpenWebIdentitySession
from app_bff.application.resolve_request_context import ResolveRequestContext
from app_bff.application.revoke_account_sessions import RevokeAccountSessions
from app_bff.application.revoke_all_web_sessions import RevokeAllWebSessions
from app_bff.application.web_caller import WebCaller
from app_bff.application.web_identity_guard import WebIdentityGuard
from app_bff.application.web_mutation_guard import WebMutationGuard
from app_bff.application.web_session_authenticator import WebSessionAuthenticator
from app_bff.application.web_session_issuer import WebSessionIssuer
from app_bff.application.web_settings import WebSettings
from app_bff.domain.module_name import ModuleName
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.bff_settings import BffSettings
from app_bff.entrypoints.direct_identity_services import DirectIdentityServices


def build_services(settings: BffSettings) -> BffServices:
    dynamodb = boto3.client("dynamodb", region_name=settings.region)
    key_ring = load_key_ring(boto3.client("ssm", region_name=settings.region), settings.session_keys_parameter)
    web = WebSettings(settings.app_origin, settings.mobile_client_id)
    clock = SystemClock()
    sealer = AesGcmValueSealer(key_ring)
    signer = HmacCsrfSigner(key_ring)
    secrets = TokenSecretSource()
    sessions = DynamoDbSessionRepository(dynamodb, settings.table_name, prefix="SESSION#IDENTITY#")
    revocations = DynamoDbRevocationRepository(dynamodb, settings.table_name)
    cognito = boto3.client("cognito-idp", region_name=settings.region)
    web_identity = CognitoMemberClient(cognito, settings.user_pool_id, settings.web_client_id, clock)
    mobile_identity = CognitoMemberClient(cognito, settings.user_pool_id, settings.mobile_client_id, clock)
    authenticator = WebSessionAuthenticator(sessions, revocations, web_identity, sealer, clock)
    mobile_authenticator = MobileAuthenticator(revocations, revocations, web, clock)
    guard = WebMutationGuard(signer, web)
    revoke = RevokeAccountSessions(revocations, web_identity, clock)
    modules = LambdaModuleClient(
        boto3.client("lambda", region_name=settings.region),
        {ModuleName.ORGANIZATIONS: settings.organizations_function, ModuleName.PEOPLE: settings.people_function},
    )
    resolver = ResolveRequestContext(modules)
    limiter = DynamoDbAttemptLimiter(dynamodb, settings.table_name)
    key = key_ring.derived(key_ring.active_key_id, KeyPurpose.IDENTITY_ATTEMPTS)
    if key is None:
        raise ValueError("The identity attempt key is missing")
    attempts = IdentityAttemptGuard(limiter, clock, lambda subject: hmac.digest(key, subject.encode(), "sha256").hex())
    issuer = f"https://cognito-idp.{settings.region}.amazonaws.com/{settings.user_pool_id}"
    keys = PyJWKClient(f"{issuer}/.well-known/jwks.json")
    direct = DirectIdentityServices(
        web=MemberAuthentication(web_identity, attempts),
        mobile=MemberAuthentication(mobile_identity, attempts),
        web_guard=WebIdentityGuard(signer, clock, secrets, settings.app_origin),
        web_sessions=OpenWebIdentitySession(
            JwksIdTokenVerifier(keys, issuer, settings.web_client_id),
            WebSessionIssuer(sessions, sealer, secrets, clock),
            revocations,
        ),
        mobile_sessions=MobileIdentitySessions(
            MobileSessionDependencies(
                mobile_identity, JwksAccessTokenVerifier(keys, issuer), mobile_authenticator, revocations, sealer, clock
            )
        ),
        attempts=attempts,
        edge_secret=settings.edge_origin_proof,
    )
    return BffServices(
        get_web_session=GetWebSession(authenticator, signer),
        logout_web=LogoutWeb(authenticator, guard, sessions, web_identity),
        revoke_all_web=RevokeAllWebSessions(authenticator, guard, sessions, revoke),
        mobile_authenticator=mobile_authenticator,
        revoke_account=revoke,
        web_caller=WebCaller(authenticator, guard),
        resolve_context=resolver,
        tenant_operations=InvokeTenantOperation(modules, resolver, limiter, clock),
        direct_identity=direct if settings.identity_enabled else None,
    )
