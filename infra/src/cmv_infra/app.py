from aws_cdk import App

from cmv_infra.app_stack import AppStack
from cmv_infra.data_stack import DataStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.module_table import ModuleTable
from cmv_infra.resource_name import resource_name


def main() -> None:
    app = App()
    environment = DeploymentEnvironment.DEV
    settings = EnvironmentSettings.from_context(app, environment)
    data = DataStack(app, resource_name(environment, "data"), environment)
    identity = IdentityStack(app, resource_name(environment, "identity"), settings)
    AppStack(app, resource_name(environment, "app"), settings, data.tables[ModuleTable.APP_BFF], identity)
    app.synth()


if __name__ == "__main__":
    main()
