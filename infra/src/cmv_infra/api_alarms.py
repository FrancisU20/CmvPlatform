from typing import Final

from aws_cdk import Duration
from aws_cdk import aws_apigatewayv2 as apigateway
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_cloudwatch_actions as cloudwatch_actions
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subscriptions
from constructs import Construct

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.resource_name import resource_name

SERVER_ERROR_PERIOD: Final = Duration.minutes(5)
SERVER_ERROR_THRESHOLD: Final = 1


class ApiAlarms(Construct):
    def __init__(self, scope: Construct, construct_id: str, settings: EnvironmentSettings) -> None:
        super().__init__(scope, construct_id)
        self._settings = settings
        self.topic = sns.Topic(self, "Topic", topic_name=resource_name(settings.environment, "alarms"))
        if settings.alarm_email:
            self.topic.add_subscription(subscriptions.EmailSubscription(settings.alarm_email))

    def watch_server_errors(self, api: apigateway.HttpApi) -> None:
        server_errors = cloudwatch.Alarm(
            self,
            "ServerErrors",
            alarm_name=resource_name(self._settings.environment, "api-5xx"),
            metric=api.metric_server_error(period=SERVER_ERROR_PERIOD, statistic=cloudwatch.Stats.SUM),
            threshold=SERVER_ERROR_THRESHOLD,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        server_errors.add_alarm_action(cloudwatch_actions.SnsAction(self.topic))
