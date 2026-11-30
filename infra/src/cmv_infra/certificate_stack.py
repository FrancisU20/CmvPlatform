from aws_cdk import Stack, Tags
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_route53 as route53
from constructs import Construct

from cmv_infra.environment_settings import PARENT_DOMAIN, EnvironmentSettings


class CertificateStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, settings: EnvironmentSettings, hosted_zone_id: str) -> None:
        super().__init__(scope, stack_id)
        zone = route53.HostedZone.from_hosted_zone_attributes(
            self, "ParentZone", hosted_zone_id=hosted_zone_id, zone_name=PARENT_DOMAIN
        )
        self.app_certificate = acm.Certificate(
            self, "AppCertificate", domain_name=settings.app_host, validation=acm.CertificateValidation.from_dns(zone)
        )
        self.api_certificate = acm.Certificate(
            self, "ApiCertificate", domain_name=settings.api_host, validation=acm.CertificateValidation.from_dns(zone)
        )
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)
