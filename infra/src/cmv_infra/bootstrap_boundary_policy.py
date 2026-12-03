from typing import Final

from aws_cdk import aws_iam as iam

from cmv_infra.access_scope import AccessScope
from cmv_infra.environment_settings import BOOTSTRAP_QUALIFIER

STACK_READ_ACTIONS: Final = (
    "cloudformation:DescribeStacks",
    "cloudformation:ListStacks",
    "cloudformation:ValidateTemplate",
    "cloudformation:GetTemplateSummary",
)


def bootstrap_boundary_statements(scope: AccessScope) -> list[iam.PolicyStatement]:
    return [
        iam.PolicyStatement(not_actions=["cloudformation:*"], resources=["*"]),
        iam.PolicyStatement(
            actions=["cloudformation:*"],
            resources=[
                scope.arn("cloudformation", "stack", f"{scope.name_pattern}/*"),
                scope.arn("cloudformation", "stack", f"CDKToolkit-{BOOTSTRAP_QUALIFIER}/*"),
            ],
        ),
        iam.PolicyStatement(actions=list(STACK_READ_ACTIONS), resources=["*"]),
    ]
