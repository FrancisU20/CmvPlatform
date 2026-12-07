from typing import Final

from aws_cdk import RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigateway
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_route53_targets as targets
from aws_cdk import aws_s3 as s3
from constructs import Construct

from cmv_infra.custom_domain import CustomDomain
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.resource_name import resource_name
from cmv_infra.web_distribution_inputs import WebDistributionInputs

WEB_API_PATH: Final = "/web/*"
SPA_REWRITE: Final = """
function handler(event) {
  var request = event.request;
  if (request.uri.indexOf('.') === -1) {
    request.uri = '/index.html';
  }
  return request;
}
"""


class WebDistribution(Construct):
    def __init__(self, scope: Construct, construct_id: str, inputs: WebDistributionInputs) -> None:
        super().__init__(scope, construct_id)
        settings = inputs.settings
        custom_domain = inputs.custom_domain
        self.bucket = s3.Bucket(
            self,
            "WebBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.RETAIN,
        )
        api_origin = origins.HttpOrigin(
            self._api_origin_host(settings, inputs.api, custom_domain),
            protocol_policy=cloudfront.OriginProtocolPolicy.HTTPS_ONLY,
            custom_headers={"X-Cmv-Auth-Origin": inputs.edge_origin_proof},
        )
        api_behavior = cloudfront.BehaviorOptions(
            origin=api_origin,
            allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
            cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
            origin_request_policy=cloudfront.OriginRequestPolicy(
                self,
                "WebApiRequests",
                header_behavior=cloudfront.OriginRequestHeaderBehavior.allow_list(
                    "Accept",
                    "Content-Type",
                    "Origin",
                    "X-CSRF-Token",
                    "Idempotency-Key",
                    "Traceparent",
                    "CloudFront-Viewer-Address",
                ),
                cookie_behavior=cloudfront.OriginRequestCookieBehavior.all(),
                query_string_behavior=cloudfront.OriginRequestQueryStringBehavior.all(),
            ),
            viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.HTTPS_ONLY,
        )
        self.distribution = cloudfront.Distribution(
            self,
            "Distribution",
            default_root_object="index.html",
            default_behavior=self._web_behavior(settings),
            additional_behaviors={WEB_API_PATH: api_behavior},
            domain_names=[settings.app_host] if custom_domain else None,
            certificate=custom_domain.app_certificate if custom_domain else None,
        )
        self._alias_records(settings, custom_domain)

    def _api_origin_host(
        self, settings: EnvironmentSettings, api: apigateway.HttpApi, custom_domain: CustomDomain | None
    ) -> str:
        if custom_domain is not None:
            return settings.api_host
        return f"{api.api_id}.execute-api.{Stack.of(self).region}.{Stack.of(self).url_suffix}"

    def _alias_records(self, settings: EnvironmentSettings, custom_domain: CustomDomain | None) -> None:
        if custom_domain is None:
            return
        target = route53.RecordTarget.from_alias(targets.CloudFrontTarget(self.distribution))
        route53.ARecord(self, "AppAlias", zone=custom_domain.zone, record_name=settings.app_host, target=target)
        route53.AaaaRecord(self, "AppAliasIpv6", zone=custom_domain.zone, record_name=settings.app_host, target=target)

    def _web_behavior(self, settings: EnvironmentSettings) -> cloudfront.BehaviorOptions:
        rewrite = cloudfront.Function(
            self,
            "SpaRewrite",
            function_name=resource_name(settings.environment, "spa-rewrite"),
            code=cloudfront.FunctionCode.from_inline(SPA_REWRITE),
            runtime=cloudfront.FunctionRuntime.JS_2_0,
        )
        return cloudfront.BehaviorOptions(
            origin=origins.S3BucketOrigin.with_origin_access_control(
                self.bucket, origin_access_levels=[cloudfront.AccessLevel.READ, cloudfront.AccessLevel.LIST]
            ),
            viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            response_headers_policy=cloudfront.ResponseHeadersPolicy.SECURITY_HEADERS,
            function_associations=[
                cloudfront.FunctionAssociation(function=rewrite, event_type=cloudfront.FunctionEventType.VIEWER_REQUEST)
            ],
        )
