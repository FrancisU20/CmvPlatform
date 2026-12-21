from typing import Final

from aws_cdk import aws_iam as iam

from cmv_infra.access_scope import AccessScope
from cmv_infra.environment_settings import BOOTSTRAP_QUALIFIER, PROJECT_TAG_KEY, PROJECT_TAG_VALUE

EDGE_SERVICES: Final = ("cognito-idp:*", "cloudfront:*", "apigateway:*", "acm:*")
ROLE_WRITE_ACTIONS: Final = (
    "iam:CreateRole",
    "iam:PutRolePolicy",
    "iam:AttachRolePolicy",
    "iam:DetachRolePolicy",
    "iam:DeleteRolePolicy",
)
ROLE_MANAGE_ACTIONS: Final = (
    "iam:GetRole",
    "iam:DeleteRole",
    "iam:GetRolePolicy",
    "iam:ListRolePolicies",
    "iam:ListAttachedRolePolicies",
    "iam:TagRole",
    "iam:UntagRole",
    "iam:UpdateRole",
    "iam:UpdateAssumeRolePolicy",
    "iam:PassRole",
)
LOG_DELIVERY_ACTIONS: Final = (
    "logs:CreateLogDelivery",
    "logs:GetLogDelivery",
    "logs:UpdateLogDelivery",
    "logs:DeleteLogDelivery",
    "logs:ListLogDeliveries",
    "logs:PutResourcePolicy",
    "logs:DescribeResourcePolicies",
    "logs:DescribeLogGroups",
)
SERVICE_LINKED_ROLES: Final = (
    "ops.apigateway.amazonaws.com",
    "delivery.logs.amazonaws.com",
    "logger.cloudfront.amazonaws.com",
    "replication.dynamodb.amazonaws.com",
)
ALARM_ACTIONS: Final = (
    "cloudwatch:PutMetricAlarm",
    "cloudwatch:DeleteAlarms",
    "cloudwatch:DescribeAlarms",
    "cloudwatch:TagResource",
    "cloudwatch:UntagResource",
    "cloudwatch:ListTagsForResource",
)
EVENT_SOURCE_MAPPING_ACTIONS: Final = (
    "lambda:GetEventSourceMapping",
    "lambda:UpdateEventSourceMapping",
    "lambda:DeleteEventSourceMapping",
    "lambda:TagResource",
    "lambda:UntagResource",
    "lambda:ListTags",
)
ACCOUNT_READ_ACTIONS: Final = (
    "dynamodb:DescribeLimits",
    "dynamodb:DescribeEndpoints",
    "application-autoscaling:Describe*",
    "cloudwatch:PutMetricData",
    "kms:DescribeKey",
    "kms:ListAliases",
)
PROTECTED_DISTRIBUTION_ACTIONS: Final = (
    "cloudfront:UpdateDistribution",
    "cloudfront:DeleteDistribution",
    "cloudfront:CreateInvalidation",
    "cloudfront:AssociateAlias",
    "cloudfront:UntagResource",
)
PROTECTED_FUNCTION_ACTIONS: Final = (
    "cloudfront:UpdateFunction",
    "cloudfront:DeleteFunction",
    "cloudfront:PublishFunction",
)
PROTECTED_CERTIFICATE_ACTIONS: Final = (
    "acm:DeleteCertificate",
    "acm:RemoveTagsFromCertificate",
    "acm:ExportCertificate",
    "acm:ImportCertificate",
)
FOREIGN_RESOURCE: Final = {"StringNotEquals": {f"aws:ResourceTag/{PROJECT_TAG_KEY}": PROJECT_TAG_VALUE}}


def execution_statements(scope: AccessScope, boundary_arn: str) -> list[iam.PolicyStatement]:
    return [
        *_named_resource_statements(scope),
        *_role_statements(scope, boundary_arn),
        *_edge_statements(scope),
        *_dns_statements(scope),
    ]


def _named_resource_statements(scope: AccessScope) -> list[iam.PolicyStatement]:
    pattern = scope.name_pattern
    return [
        iam.PolicyStatement(actions=["dynamodb:*"], resources=[scope.arn("dynamodb", "table", pattern)]),
        iam.PolicyStatement(actions=["lambda:*"], resources=[scope.arn("lambda", "function", pattern, colon=True)]),
        iam.PolicyStatement(
            actions=["lambda:CreateEventSourceMapping"],
            resources=["*"],
            conditions={"ArnLike": {"lambda:FunctionArn": scope.arn("lambda", "function", pattern, colon=True)}},
        ),
        iam.PolicyStatement(
            actions=list(EVENT_SOURCE_MAPPING_ACTIONS),
            resources=[scope.arn("lambda", "event-source-mapping", "*", colon=True)],
        ),
        iam.PolicyStatement(actions=["lambda:ListEventSourceMappings"], resources=["*"]),
        iam.PolicyStatement(actions=["sqs:*"], resources=[scope.stack.format_arn(service="sqs", resource=pattern)]),
        iam.PolicyStatement(actions=["sns:*"], resources=[scope.stack.format_arn(service="sns", resource=pattern)]),
        iam.PolicyStatement(
            actions=list(ALARM_ACTIONS), resources=[scope.arn("cloudwatch", "alarm", pattern, colon=True)]
        ),
        iam.PolicyStatement(
            actions=["logs:*"],
            resources=[
                scope.arn("logs", "log-group", f"/aws/lambda/{pattern}", colon=True),
                scope.arn("logs", "log-group", f"/aws/apigateway/{pattern}", colon=True),
            ],
        ),
        iam.PolicyStatement(actions=list(LOG_DELIVERY_ACTIONS), resources=["*"]),
        iam.PolicyStatement(actions=list(ACCOUNT_READ_ACTIONS), resources=["*"]),
        iam.PolicyStatement(actions=["s3:*"], resources=scope.bucket_arns),
        iam.PolicyStatement(actions=["s3:GetObject"], resources=[scope.asset_objects_arn]),
        iam.PolicyStatement(
            actions=["ssm:GetParameter", "ssm:GetParameters"],
            resources=[
                scope.arn("ssm", "parameter", f"cdk-bootstrap/{BOOTSTRAP_QUALIFIER}/*"),
                scope.arn("ssm", "parameter", "cmv/*"),
            ],
        ),
    ]


def _role_statements(scope: AccessScope, boundary_arn: str) -> list[iam.PolicyStatement]:
    roles = scope.global_arn("iam", "role", scope.name_pattern)
    return [
        iam.PolicyStatement(
            actions=list(ROLE_WRITE_ACTIONS),
            resources=[roles],
            conditions={"StringEquals": {"iam:PermissionsBoundary": boundary_arn}},
        ),
        iam.PolicyStatement(actions=list(ROLE_MANAGE_ACTIONS), resources=[roles]),
        iam.PolicyStatement(
            actions=["iam:CreateServiceLinkedRole"],
            resources=["*"],
            conditions={"StringEquals": {"iam:AWSServiceName": list(SERVICE_LINKED_ROLES)}},
        ),
    ]


def _edge_statements(scope: AccessScope) -> list[iam.PolicyStatement]:
    return [
        iam.PolicyStatement(actions=list(EDGE_SERVICES), resources=["*"]),
        iam.PolicyStatement(
            effect=iam.Effect.DENY,
            actions=["cognito-idp:*"],
            resources=[scope.arn("cognito-idp", "userpool", "*")],
            conditions=FOREIGN_RESOURCE,
        ),
        iam.PolicyStatement(
            effect=iam.Effect.DENY,
            actions=list(PROTECTED_DISTRIBUTION_ACTIONS),
            resources=[scope.global_arn("cloudfront", "distribution", "*")],
            conditions=FOREIGN_RESOURCE,
        ),
        iam.PolicyStatement(
            effect=iam.Effect.DENY,
            actions=list(PROTECTED_FUNCTION_ACTIONS),
            not_resources=[scope.global_arn("cloudfront", "function", scope.name_pattern)],
        ),
        iam.PolicyStatement(
            effect=iam.Effect.DENY,
            actions=list(PROTECTED_CERTIFICATE_ACTIONS),
            resources=[scope.arn("acm", "certificate", "*")],
            conditions=FOREIGN_RESOURCE,
        ),
    ]


def _dns_statements(scope: AccessScope) -> list[iam.PolicyStatement]:
    partition = scope.stack.partition
    zone = f"arn:{partition}:route53:::hostedzone/{scope.hosted_zone_id}"
    hosts = (scope.settings.app_host, scope.settings.api_host)
    return [
        iam.PolicyStatement(
            actions=["route53:ChangeResourceRecordSets"],
            resources=[zone],
            conditions={
                "ForAllValues:StringLike": {
                    "route53:ChangeResourceRecordSetsNormalizedRecordNames": [
                        *hosts,
                        *(f"_*.{host}" for host in hosts),
                    ]
                }
            },
        ),
        iam.PolicyStatement(actions=["route53:GetHostedZone", "route53:ListResourceRecordSets"], resources=[zone]),
        iam.PolicyStatement(actions=["route53:GetChange"], resources=[f"arn:{partition}:route53:::change/*"]),
        iam.PolicyStatement(actions=["route53:ListHostedZones", "route53:ListHostedZonesByName"], resources=["*"]),
    ]
