from dataclasses import replace
from unittest.mock import ANY

import pytest
from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.enrollment_retention import OPEN_ENROLLMENT_RETENTION_SECONDS
from organizations.domain.site_status import SiteStatus
from organizations.domain.tenant_lifecycle import TenantLifecycle
from organizations_doubles.organizations_harness import (
    ACCOUNT_ID,
    CUENCA,
    IBARRA,
    NORTH,
    QUITO,
    SOUTH,
    TABLE_NAME,
    OrganizationsHarness,
    body,
    problem_code,
)

OTHER_ACCOUNT = "6f1b8d0e-0000-4000-8000-000000000032"
UNKNOWN_TENANT = "6f1b8d0e-0000-4000-8000-0000000c0001"


def _status(organizations: OrganizationsHarness) -> object:
    return body(organizations.invoke("GetMyEnrollment", {"tenantId": NORTH.tenant_id}))["enrollmentStatus"]


def _enrollment_item(organizations: OrganizationsHarness) -> dict[str, object]:
    key = {"pk": {"S": f"TENANT#{NORTH.tenant_id}"}, "sk": {"S": f"ENROLLMENT#{ACCOUNT_ID}"}}
    return dict(organizations.dynamodb.get_item(TableName=TABLE_NAME, Key=key)["Item"])


def test_start_enrollment_completes_membership_and_clears_applicant_names(
    organizations: OrganizationsHarness,
) -> None:
    started = organizations.start()

    relayed = organizations.relay_pending()

    assert started["outcome"] == "Accepted"
    assert body(started)["enrollmentStatus"] == "InProgress"
    assert relayed == {"batchItemFailures": []}
    assert _status(organizations) == "Completed"
    assert {"givenName", "familyName", "expiresAt"}.isdisjoint(_enrollment_item(organizations))
    assert organizations.people.confirmed == set(organizations.people.registered.values())


def _membership_status(organizations: OrganizationsHarness) -> object:
    person_id = organizations.people.registered[ACCOUNT_ID]
    key = {"pk": {"S": f"TENANT#{NORTH.tenant_id}"}, "sk": {"S": f"MEMBERSHIP#{person_id}"}}
    return organizations.dynamodb.get_item(TableName=TABLE_NAME, Key=key)["Item"]["membershipStatus"]["S"]


def test_start_enrollment_replays_same_key_and_rejects_reused_key_with_other_payload(
    organizations: OrganizationsHarness,
) -> None:
    first = organizations.start()

    replayed = organizations.start()
    reused = organizations.start(fingerprint="b" * 64)
    other_key = organizations.start(key="6f1b8d0e-0000-4000-8000-000000000072")

    assert replayed == first
    assert problem_code(reused) == "IDEMPOTENCY_KEY_REUSED"
    assert other_key["outcome"] == "Succeeded"
    assert body(other_key)["enrollmentStatus"] == "InProgress"


@pytest.mark.parametrize(
    ("lifecycle", "policy", "tenant_id"),
    [
        (TenantLifecycle.ACTIVE, EnrollmentPolicy.OPEN, UNKNOWN_TENANT),
        (TenantLifecycle.SUSPENDED, EnrollmentPolicy.OPEN, NORTH.tenant_id),
        (TenantLifecycle.CLOSED, EnrollmentPolicy.OPEN, NORTH.tenant_id),
        (TenantLifecycle.ACTIVE, EnrollmentPolicy.CLOSED, NORTH.tenant_id),
    ],
)
def test_enrollment_tenant_not_accepting_answers_the_same_not_found(
    organizations: OrganizationsHarness, lifecycle: TenantLifecycle, policy: EnrollmentPolicy, tenant_id: str
) -> None:
    organizations.change_tenant(lifecycle, policy)

    options = organizations.invoke("GetEnrollmentOptions", {"tenantId": tenant_id})
    started = organizations.start(tenantId=tenant_id)

    assert problem_code(options) == problem_code(started) == "TENANT_NOT_FOUND"


def test_start_enrollment_site_of_another_tenant_is_not_found(organizations: OrganizationsHarness) -> None:
    started = organizations.start(primarySiteId=CUENCA.site_id)

    assert problem_code(started) == "SITE_NOT_FOUND"


def test_advance_enrollment_tenant_suspended_mid_process_rejects_without_membership(
    organizations: OrganizationsHarness,
) -> None:
    organizations.people.after_register = lambda: organizations.change_tenant(
        TenantLifecycle.SUSPENDED, EnrollmentPolicy.OPEN
    )
    organizations.start()

    organizations.relay_pending()

    item = _enrollment_item(organizations)
    assert item["enrollmentStatus"] == {"S": "Rejected"}
    assert item["rejection"] == {"S": "TENANT_NOT_ACCEPTING"}
    assert {"givenName", "familyName"}.isdisjoint(item)
    assert organizations.people.confirmed == set()


def test_advance_enrollment_people_unavailable_is_retried_until_completed(organizations: OrganizationsHarness) -> None:
    organizations.people.unavailable = True
    organizations.start()

    failed = organizations.relay_pending()
    pending = _status(organizations)
    expiring = "expiresAt" in _enrollment_item(organizations)
    organizations.people.unavailable = False
    organizations.relay_pending()

    assert failed == {"batchItemFailures": [{"itemIdentifier": ANY}]}
    assert '"errorCode":"PEOPLE_UNAVAILABLE"' in organizations.logs.getvalue()
    assert pending == "InProgress"
    assert expiring
    assert _status(organizations) == "Completed"


def test_advance_enrollment_lost_person_rejects_and_withdraws_so_a_new_enrollment_completes(
    organizations: OrganizationsHarness,
) -> None:
    organizations.people.confirmation_rejection = "REGISTRATION_NOT_FOUND"
    organizations.start()
    organizations.relay_pending()
    rejected = _enrollment_item(organizations)
    withdrawn = _membership_status(organizations)
    organizations.people.confirmation_rejection = None

    organizations.start(key="6f1b8d0e-0000-4000-8000-000000000073")
    organizations.relay_pending()

    assert rejected["rejection"] == {"S": "PERSON_REJECTED"}
    assert {"givenName", "familyName", "expiresAt"}.isdisjoint(rejected)
    assert withdrawn == "Withdrawn"
    assert _status(organizations) == "Completed"
    assert _membership_status(organizations) == "Pending"


def test_advance_enrollment_other_confirmation_problem_is_retried_without_rejecting(
    organizations: OrganizationsHarness,
) -> None:
    organizations.people.confirmation_rejection = "PERSON_CONFLICT"
    organizations.start()

    failed = organizations.relay_pending()

    assert failed == {"batchItemFailures": [{"itemIdentifier": ANY}]}
    assert _status(organizations) == "InProgress"
    assert _membership_status(organizations) == "Pending"


def test_start_enrollment_after_an_expired_enrollment_replaces_its_pending_membership(
    organizations: OrganizationsHarness,
) -> None:
    organizations.people.confirmation_rejection = "PERSON_CONFLICT"
    organizations.start()
    organizations.relay_pending()
    organizations.people.confirmation_rejection = None
    organizations.clock.current += OPEN_ENROLLMENT_RETENTION_SECONDS + 1

    restarted = organizations.start(key="6f1b8d0e-0000-4000-8000-000000000074")
    organizations.relay_pending()

    assert restarted["outcome"] == "Accepted"
    assert _status(organizations) == "Completed"
    assert _membership_status(organizations) == "Pending"


def test_resolve_membership_context_does_not_widen_access_when_ids_are_tampered(
    organizations: OrganizationsHarness,
) -> None:
    organizations.start()
    organizations.relay_pending()
    person_id = organizations.people.registered[ACCOUNT_ID]
    own: dict[str, object] = {"tenantId": NORTH.tenant_id, "personId": person_id, "siteId": None}

    resolved = organizations.invoke("ResolveMembershipContext", own)
    other_account = organizations.invoke("ResolveMembershipContext", own, account_id=OTHER_ACCOUNT)
    other_tenant = organizations.invoke("ResolveMembershipContext", {**own, "tenantId": SOUTH.tenant_id})
    foreign_site = organizations.invoke("ResolveMembershipContext", {**own, "siteId": CUENCA.site_id})
    organizations.tenants.save(NORTH, (replace(IBARRA, status=SiteStatus.CLOSED),))
    closed_site = organizations.invoke("ResolveMembershipContext", {**own, "siteId": IBARRA.site_id})

    assert body(resolved) == {
        "tenantId": NORTH.tenant_id,
        "personId": person_id,
        "membershipStatus": "Pending",
        "activeSiteId": QUITO.site_id,
        "primarySiteId": QUITO.site_id,
        "grants": [],
    }
    assert problem_code(other_account) == problem_code(other_tenant) == "MEMBERSHIP_NOT_FOUND"
    assert problem_code(foreign_site) == problem_code(closed_site) == "SITE_NOT_FOUND"
