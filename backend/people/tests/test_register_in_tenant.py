import pytest
from people.domain.retention import PROVISIONAL_RETENTION_SECONDS
from people_doubles.people_harness import ACCOUNT_ID, TABLE_NAME, TENANT_ID, PeopleHarness

FIRST_REFERENCE = "6f1b8d0e-0000-4000-8000-000000000061"
SECOND_REFERENCE = "6f1b8d0e-0000-4000-8000-000000000062"


THIRD_REFERENCE = "6f1b8d0e-0000-4000-8000-000000000063"


def _register(people: PeopleHarness, reference: str, given_name: str = "Persona") -> dict[str, object]:
    return people.invoke(
        people.process,
        "RegisterInTenant",
        {
            "accountId": ACCOUNT_ID,
            "tenantId": TENANT_ID,
            "processReference": reference,
            "givenName": given_name,
            "familyName": "Sintética",
        },
    )


def _resolve(people: PeopleHarness) -> object:
    result = people.invoke(people.api, "ResolvePersonForAccount", {"accountId": ACCOUNT_ID, "tenantId": TENANT_ID})
    body = result["body"]
    return body["personId"] if isinstance(body, dict) else None


def _person_id(result: dict[str, object]) -> object:
    body = result["body"]
    return body["personId"] if isinstance(body, dict) else None


def test_register_in_tenant_person_stays_hidden_until_confirmed(people: PeopleHarness) -> None:
    registered = _person_id(_register(people, FIRST_REFERENCE))

    hidden = _resolve(people)
    confirmed = people.invoke(
        people.process, "ConfirmPersonRegistration", {"tenantId": TENANT_ID, "processReference": FIRST_REFERENCE}
    )

    assert hidden is None
    assert _person_id(confirmed) == registered
    assert _resolve(people) == registered


def test_register_in_tenant_retry_and_new_reference_reuse_the_same_person(people: PeopleHarness) -> None:
    first = _person_id(_register(people, FIRST_REFERENCE))

    retried = _person_id(_register(people, FIRST_REFERENCE))
    reenrolled = _person_id(_register(people, SECOND_REFERENCE))

    assert first == retried == reenrolled


def test_register_in_tenant_reusing_a_provisional_person_renews_its_name_and_retention(people: PeopleHarness) -> None:
    first = _person_id(_register(people, FIRST_REFERENCE))
    people.clock.current += PROVISIONAL_RETENTION_SECONDS - 10
    _register(people, SECOND_REFERENCE, given_name="Corregida")
    stored = people.dynamodb.get_item(
        TableName=TABLE_NAME, Key={"pk": {"S": f"TENANT#{TENANT_ID}"}, "sk": {"S": f"PERSON#{first}"}}
    )["Item"]
    people.clock.current += 20

    third = _person_id(_register(people, THIRD_REFERENCE))

    assert stored["givenName"] == {"S": "Corregida"}
    assert third == first


def test_register_in_tenant_after_retention_creates_a_new_person(people: PeopleHarness) -> None:
    first = _person_id(_register(people, FIRST_REFERENCE))
    people.clock.current += PROVISIONAL_RETENTION_SECONDS + 1

    second = _person_id(_register(people, SECOND_REFERENCE))

    assert second != first


@pytest.mark.parametrize(
    ("handler_name", "operation", "payload", "code"),
    [
        ("api", "RegisterInTenant", {}, "OPERATION_UNKNOWN"),
        ("process", "ResolvePersonForAccount", {}, "OPERATION_UNKNOWN"),
        (
            "api",
            "ResolvePersonForAccount",
            {"accountId": "6f1b8d0e-0000-4000-8000-000000000032", "tenantId": TENANT_ID},
            "ACCOUNT_MISMATCH",
        ),
    ],
)
def test_people_handler_rejects_operations_outside_its_caller_or_account(
    people: PeopleHarness, handler_name: str, operation: str, payload: dict[str, object], code: str
) -> None:
    result = people.invoke(getattr(people, handler_name), operation, payload)

    problem = result["problem"]
    assert isinstance(problem, dict)
    assert problem["code"] == code
