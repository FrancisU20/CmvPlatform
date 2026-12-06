from dataclasses import dataclass

from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_

from cmv_infra.identity_stack import IdentityStack


@dataclass(frozen=True)
class BffDependencies:
    table: dynamodb.ITableV2
    identity: IdentityStack
    organizations: lambda_.IFunction
    people: lambda_.IFunction
