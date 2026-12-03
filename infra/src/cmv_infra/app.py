from aws_cdk import App, Stack
from aws_cdk import aws_iam as iam

from cmv_infra.app_stack import AppStack
from cmv_infra.app_stack_inputs import AppStackInputs
from cmv_infra.certificate_stack import CertificateStack
from cmv_infra.data_stack import DataStack
from cmv_infra.deploy_access_stack import BOUNDARY_POLICY_NAME, DeployAccessStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.module_table import ModuleTable
from cmv_infra.resource_name import resource_name


def apply_boundary(stack: Stack) -> None:
    boundary = iam.ManagedPolicy.from_managed_policy_name(stack, "PermissionsBoundary", BOUNDARY_POLICY_NAME)
    iam.PermissionsBoundary.of(stack).apply(boundary)


def main() -> None:
    app = App()
    environment = DeploymentEnvironment.DEV
    settings = EnvironmentSettings.from_context(app, environment)
    if settings.github_repository:
        DeployAccessStack(app, resource_name(environment, "deploy-access"), settings)
    certificates = (
        CertificateStack(app, resource_name(environment, "certificates"), settings, settings.hosted_zone_id)
        if settings.hosted_zone_id
        else None
    )
    data = DataStack(app, resource_name(environment, "data"), environment)
    identity = IdentityStack(app, resource_name(environment, "identity"), settings)
    application = AppStack(
        app,
        resource_name(environment, "app"),
        AppStackInputs(
            settings=settings,
            table=data.tables[ModuleTable.APP_BFF],
            identity=identity,
            custom_domain=certificates.custom_domain if certificates else None,
        ),
    )
    apply_boundary(data)
    apply_boundary(identity)
    apply_boundary(application)
    app.synth()


if __name__ == "__main__":
    main()
