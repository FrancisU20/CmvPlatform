from dataclasses import dataclass

from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_route53 as route53


@dataclass(frozen=True)
class CustomDomain:
    zone: route53.IHostedZone
    app_certificate: acm.ICertificate
    api_certificate: acm.ICertificate
