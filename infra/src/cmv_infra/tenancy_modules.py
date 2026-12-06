from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Final

from aws_cdk import Duration
from aws_cdk import aws_cloudwatch as cloudwatch
from aws_cdk import aws_cloudwatch_actions as cloudwatch_actions
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_lambda_event_sources as event_sources
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sqs as sqs
from constructs import Construct

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.lambda_package import LambdaPackage
from cmv_infra.module_function import module_function
from cmv_infra.module_function_spec import ModuleFunctionSpec
from cmv_infra.module_table import ModuleTable
from cmv_infra.resource_name import resource_name

SHARED_ROOTS: Final = (Path("backend/observability/src/observability"), Path("backend/messaging/src/messaging"))
ORGANIZATIONS_PACKAGE: Final = LambdaPackage(
    project="cmv-organizations",
    handler="",
    source_roots=(Path("backend/organizations/src/organizations"), *SHARED_ROOTS),
)
PEOPLE_PACKAGE: Final = LambdaPackage(
    project="cmv-people",
    handler="",
    source_roots=(Path("backend/people/src/people"), *SHARED_ROOTS),
)
PROCESS_TIMEOUT_SECONDS: Final = 30


def _spec(
    component: str, package: LambdaPackage, handler: str, environment: Mapping[str, str] | None = None
) -> ModuleFunctionSpec:
    return ModuleFunctionSpec(
        component=component,
        package=replace(package, handler=handler),
        asset_root=package.source_roots[0].parents[1],
        environment=environment or {},
    )


VISIBILITY_TIMEOUT: Final = Duration.seconds(PROCESS_TIMEOUT_SECONDS * 6)
MAX_RECEIVE_COUNT: Final = 5
DLQ_RETENTION: Final = Duration.days(14)
PROCESS_BATCH_SIZE: Final = 5
RELAY_BATCH_SIZE: Final = 10
RELAY_RETRY_ATTEMPTS: Final = 10
OUTBOX_PREFIX: Final = "OUTBOX#"
DLQ_PERIOD: Final = Duration.minutes(5)


class TenancyModules(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        settings: EnvironmentSettings,
        tables: Mapping[ModuleTable, dynamodb.ITableV2],
        alarm_topic: sns.ITopic,
    ) -> None:
        super().__init__(scope, construct_id)
        self._settings = settings
        organizations_table = tables[ModuleTable.ORGANIZATIONS]
        people_table = tables[ModuleTable.PEOPLE]
        self.people = self._function(
            "PeopleApi",
            _spec("people", PEOPLE_PACKAGE, "people.entrypoints.handler.api_handler"),
            people_table,
            writes=False,
        )
        people_process = self._function(
            "PeopleProcess",
            _spec("people-process", PEOPLE_PACKAGE, "people.entrypoints.handler.process_handler"),
            people_table,
        )
        self.organizations = self._function(
            "OrganizationsApi",
            _spec("organizations", ORGANIZATIONS_PACKAGE, "organizations.entrypoints.handler.api_handler"),
            organizations_table,
        )
        dead_letters = self._queue("ProcessDeadLetters", "organizations-process-dlq", None)
        queue = self._queue(
            "ProcessQueue",
            "organizations-process",
            sqs.DeadLetterQueue(queue=dead_letters, max_receive_count=MAX_RECEIVE_COUNT),
        )
        process = self._function(
            "OrganizationsProcess",
            replace(
                _spec(
                    "organizations-process",
                    ORGANIZATIONS_PACKAGE,
                    "organizations.entrypoints.handler.process_handler",
                    {"PEOPLE_PROCESS_FUNCTION": people_process.function_name},
                ),
                timeout_seconds=PROCESS_TIMEOUT_SECONDS,
            ),
            organizations_table,
        )
        people_process.grant_invoke(process)
        process.add_event_source(
            event_sources.SqsEventSource(queue, batch_size=PROCESS_BATCH_SIZE, report_batch_item_failures=True)
        )
        relay_dead_letters = self._queue("RelayDeadLetters", "organizations-relay-dlq", None)
        relay = self._function(
            "OrganizationsRelay",
            _spec(
                "organizations-relay",
                ORGANIZATIONS_PACKAGE,
                "organizations.entrypoints.handler.relay_handler",
                {"PROCESS_QUEUE_URL": queue.queue_url},
            ),
            None,
        )
        queue.grant_send_messages(relay)
        relay.add_event_source(
            event_sources.DynamoEventSource(
                organizations_table,
                starting_position=lambda_.StartingPosition.TRIM_HORIZON,
                batch_size=RELAY_BATCH_SIZE,
                retry_attempts=RELAY_RETRY_ATTEMPTS,
                report_batch_item_failures=True,
                on_failure=event_sources.SqsDlq(relay_dead_letters),
                filters=[
                    lambda_.FilterCriteria.filter(
                        {
                            "eventName": lambda_.FilterRule.is_equal("INSERT"),
                            "dynamodb": {"Keys": {"pk": {"S": lambda_.FilterRule.begins_with(OUTBOX_PREFIX)}}},
                        }
                    )
                ],
            )
        )
        self._alarm("ProcessDeadLetterAlarm", "organizations-process-dlq", dead_letters, alarm_topic)
        self._alarm("RelayDeadLetterAlarm", "organizations-relay-dlq", relay_dead_letters, alarm_topic)

    def _function(
        self, construct_id: str, spec: ModuleFunctionSpec, table: dynamodb.ITableV2 | None, *, writes: bool = True
    ) -> lambda_.Function:
        table_environment = {"TABLE_NAME": table.table_name} if table is not None else {}
        function = module_function(
            Construct(self, construct_id),
            self._settings,
            replace(spec, environment={**table_environment, **spec.environment}),
        )
        if table is not None and writes:
            table.grant_read_write_data(function)
        if table is not None and not writes:
            table.grant_read_data(function)
        return function

    def _queue(self, construct_id: str, component: str, dead_letters: sqs.DeadLetterQueue | None) -> sqs.Queue:
        return sqs.Queue(
            self,
            construct_id,
            queue_name=resource_name(self._settings.environment, component),
            visibility_timeout=VISIBILITY_TIMEOUT,
            retention_period=DLQ_RETENTION,
            enforce_ssl=True,
            dead_letter_queue=dead_letters,
        )

    def _alarm(self, construct_id: str, component: str, queue: sqs.IQueue, topic: sns.ITopic) -> None:
        alarm = cloudwatch.Alarm(
            self,
            construct_id,
            alarm_name=resource_name(self._settings.environment, component),
            metric=queue.metric_approximate_number_of_messages_visible(
                period=DLQ_PERIOD, statistic=cloudwatch.Stats.MAXIMUM
            ),
            threshold=1,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        alarm.add_alarm_action(cloudwatch_actions.SnsAction(topic))
