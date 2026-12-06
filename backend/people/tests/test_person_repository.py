import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber
from people.adapters.dynamodb_person_repository import DynamoDbPersonRepository
from people_doubles.people_harness import ACCOUNT_ID, TABLE_NAME, TENANT_ID, PeopleHarness

PERSON_ID = "6f1b8d0e-0000-4000-8000-000000000041"


def test_confirm_transaction_conflict_is_raised_for_retry_not_reported_as_not_found(people: PeopleHarness) -> None:
    repository = DynamoDbPersonRepository(people.dynamodb, TABLE_NAME, people.clock)

    with Stubber(people.dynamodb) as stubber:
        stubber.add_client_error(
            "transact_write_items",
            service_error_code="TransactionCanceledException",
            modeled_fields={"CancellationReasons": [{"Code": "TransactionConflict"}, {"Code": "None"}]},
        )
        with pytest.raises(ClientError):
            repository.confirm(TENANT_ID, PERSON_ID, ACCOUNT_ID)
