from aws_cdk import App
from aws_cdk.assertions import Template
from cmv_infra.data_stack import DataStack
from cmv_infra.deployment_environment import DeploymentEnvironment


def test_data_stack_dev_creates_one_on_demand_table_per_module() -> None:
    template = Template.from_stack(DataStack(App(), "cmv-dev-data", DeploymentEnvironment.DEV))

    tables = template.find_resources("AWS::DynamoDB::GlobalTable").values()
    properties = [table["Properties"] for table in tables]

    assert sorted(item["TableName"] for item in properties) == [
        "cmv-dev-app-bff",
        "cmv-dev-document-verification",
        "cmv-dev-email",
        "cmv-dev-households",
        "cmv-dev-organizations",
        "cmv-dev-people",
    ]
    assert all(item["BillingMode"] == "PAY_PER_REQUEST" for item in properties)
    assert all("PointInTimeRecoverySpecification" not in replica for item in properties for replica in item["Replicas"])
    assert {
        item["TableName"]: item.get("StreamSpecification") for item in properties if "StreamSpecification" in item
    } == {"cmv-dev-organizations": {"StreamViewType": "NEW_IMAGE"}}
