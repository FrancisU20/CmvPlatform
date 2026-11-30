from aws_cdk import App

from cmv_infra.data_stack import DataStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.resource_name import resource_name


def main() -> None:
    app = App()
    environment = DeploymentEnvironment.DEV
    DataStack(app, resource_name(environment, "data"), environment)
    app.synth()


if __name__ == "__main__":
    main()
