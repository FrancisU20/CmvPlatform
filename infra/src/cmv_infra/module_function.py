from pathlib import Path
from typing import Final

from aws_cdk import AssetHashType, BundlingOptions, DockerImage, Duration, RemovalPolicy
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.module_function_spec import ModuleFunctionSpec
from cmv_infra.resource_name import resource_name
from cmv_infra.uv_local_bundling import UvLocalBundling

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[3]
LOG_RETENTION: Final = logs.RetentionDays.ONE_WEEK
BUILD_IMAGE: Final = "public.ecr.aws/sam/build-python3.14"


def module_function(scope: Construct, settings: EnvironmentSettings, spec: ModuleFunctionSpec) -> lambda_.Function:
    name = resource_name(settings.environment, spec.component)
    return lambda_.Function(
        scope,
        "Function",
        function_name=name,
        runtime=lambda_.Runtime.PYTHON_3_14,
        architecture=lambda_.Architecture.ARM_64,
        handler=spec.package.handler,
        code=lambda_.Code.from_asset(
            str(REPOSITORY_ROOT / spec.asset_root),
            asset_hash_type=AssetHashType.OUTPUT,
            bundling=BundlingOptions(
                image=DockerImage.from_registry(BUILD_IMAGE),
                local=UvLocalBundling(spec.package, settings.environment, REPOSITORY_ROOT),
            ),
        ),
        memory_size=spec.memory_mb,
        timeout=Duration.seconds(spec.timeout_seconds),
        tracing=lambda_.Tracing.ACTIVE,
        log_group=logs.LogGroup(
            scope,
            "Logs",
            log_group_name=f"/aws/lambda/{name}",
            retention=LOG_RETENTION,
            removal_policy=RemovalPolicy.DESTROY,
        ),
        environment={
            "ENVIRONMENT": settings.environment,
            "POWERTOOLS_SERVICE_NAME": spec.component,
            **spec.environment,
        },
    )
