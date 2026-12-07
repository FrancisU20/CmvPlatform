from aws_cdk import aws_iam as iam

from cmv_infra.access_scope import AccessScope
from cmv_infra.environment_settings import PROJECT_TAG_KEY, PROJECT_TAG_VALUE


def boundary_statements(scope: AccessScope) -> list[iam.PolicyStatement]:
    pattern = scope.name_pattern
    return [
        iam.PolicyStatement(actions=["dynamodb:*"], resources=[scope.arn("dynamodb", "table", pattern)]),
        iam.PolicyStatement(actions=["dynamodb:ListStreams"], resources=["*"]),
        iam.PolicyStatement(actions=["sqs:*"], resources=[scope.stack.format_arn(service="sqs", resource=pattern)]),
        iam.PolicyStatement(
            actions=["lambda:InvokeFunction"], resources=[scope.arn("lambda", "function", pattern, colon=True)]
        ),
        iam.PolicyStatement(actions=["s3:*"], resources=scope.bucket_arns),
        iam.PolicyStatement(
            actions=["ssm:GetParameter", "ssm:GetParameters"], resources=[scope.arn("ssm", "parameter", "cmv/*")]
        ),
        iam.PolicyStatement(
            actions=["kms:Decrypt"],
            resources=["*"],
            conditions={"StringEquals": {"kms:ViaService": f"ssm.{scope.stack.region}.amazonaws.com"}},
        ),
        iam.PolicyStatement(
            actions=["cognito-idp:*"],
            resources=[scope.arn("cognito-idp", "userpool", "*")],
            conditions={"StringEquals": {f"aws:ResourceTag/{PROJECT_TAG_KEY}": PROJECT_TAG_VALUE}},
        ),
        iam.PolicyStatement(
            actions=["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
            resources=[scope.arn("logs", "log-group", f"/aws/lambda/{pattern}", colon=True)],
        ),
        iam.PolicyStatement(
            actions=[
                "xray:PutTraceSegments",
                "xray:PutTelemetryRecords",
                "xray:GetSamplingRules",
                "xray:GetSamplingTargets",
            ],
            resources=["*"],
        ),
    ]
