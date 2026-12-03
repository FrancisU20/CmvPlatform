from dataclasses import dataclass

from aws_cdk import ArnFormat, Stack

from cmv_infra.environment_settings import BOOTSTRAP_QUALIFIER, EnvironmentSettings
from cmv_infra.resource_name import resource_name


@dataclass(frozen=True)
class AccessScope:
    stack: Stack
    settings: EnvironmentSettings
    hosted_zone_id: str

    @property
    def name_pattern(self) -> str:
        return resource_name(self.settings.environment, "*")

    @property
    def bucket_arns(self) -> list[str]:
        return [
            f"arn:{self.stack.partition}:s3:::{self.name_pattern}",
            f"arn:{self.stack.partition}:s3:::{self.name_pattern}/*",
        ]

    @property
    def asset_objects_arn(self) -> str:
        return f"arn:{self.stack.partition}:s3:::cdk-{BOOTSTRAP_QUALIFIER}-assets-*/*"

    def arn(self, service: str, resource: str, resource_name: str, *, colon: bool = False) -> str:
        arn_format = ArnFormat.COLON_RESOURCE_NAME if colon else ArnFormat.SLASH_RESOURCE_NAME
        return self.stack.format_arn(
            service=service, resource=resource, resource_name=resource_name, arn_format=arn_format
        )

    def global_arn(self, service: str, resource: str, resource_name: str) -> str:
        return self.stack.format_arn(service=service, region="", resource=resource, resource_name=resource_name)
