from typing import Final

from cmv_infra.deployment_environment import DeploymentEnvironment

PROJECT_PREFIX: Final = "cmv"


def resource_name(environment: DeploymentEnvironment, component: str) -> str:
    return f"{PROJECT_PREFIX}-{environment}-{component}"
