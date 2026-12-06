from messaging.json_value import JsonValue

from organizations.application.enrollment_options import EnrollmentOptions
from organizations.application.enrollment_view import EnrollmentView
from organizations.application.membership_context import MembershipContext
from organizations.domain.grant import Grant


def options_body(options: EnrollmentOptions) -> dict[str, JsonValue]:
    return {
        "tenantId": options.tenant.tenant_id,
        "displayName": options.tenant.display_name,
        "sites": [{"siteId": site.site_id, "displayName": site.display_name} for site in options.sites],
    }


def enrollment_body(view: EnrollmentView) -> dict[str, JsonValue]:
    return {
        "tenantId": view.tenant_id,
        "enrollmentStatus": view.status.value,
        "reasonCode": view.reason.value if view.reason else None,
    }


def _grant_body(grant: Grant) -> dict[str, JsonValue]:
    actions: list[JsonValue] = [*sorted(grant.actions)]
    return {
        "scope": {
            "kind": grant.kind.value,
            "siteId": grant.site_id,
            "resourceType": grant.resource_type,
            "resourceId": grant.resource_id,
        },
        "actions": actions,
    }


def membership_body(context: MembershipContext) -> dict[str, JsonValue]:
    return {
        "tenantId": context.tenant_id,
        "personId": context.person_id,
        "membershipStatus": context.status.value,
        "activeSiteId": context.active_site_id,
        "primarySiteId": context.primary_site_id,
        "grants": [_grant_body(grant) for grant in context.grants],
    }
