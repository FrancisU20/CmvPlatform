from aws_cdk import App

from cmv_infra.app_stack import AppStack
from cmv_infra.app_stack_inputs import AppStackInputs
from cmv_infra.certificate_stack import CertificateStack
from cmv_infra.data_stack import DataStack
from cmv_infra.deploy_access_stack import DeployAccessStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.module_table import ModuleTable
from cmv_infra.resource_name import resource_name


def main() -> None:
    app = App()
    environment = DeploymentEnvironment.DEV
    settings = EnvironmentSettings.from_context(app, environment)
    if settings.github_repository:
        DeployAccessStack(app, resource_name(environment, "deploy-access"), settings, settings.github_repository)
    certificates = (
        CertificateStack(app, resource_name(environment, "certificates"), settings, settings.hosted_zone_id)
        if settings.hosted_zone_id
        else None
    )
    data = DataStack(app, resource_name(environment, "data"), environment)
    identity = IdentityStack(app, resource_name(environment, "identity"), settings)
    AppStack(
        app,
        resource_name(environment, "app"),
        AppStackInputs(
            settings=settings,
            table=data.tables[ModuleTable.APP_BFF],
            identity=identity,
            app_certificate=certificates.app_certificate if certificates else None,
            api_certificate=certificates.api_certificate if certificates else None,
        ),
    )
    app.synth()


if __name__ == "__main__":
    main()
