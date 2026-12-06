from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from people.adapters.dynamodb_item import (
    CONDITIONAL_CHECK_FAILED,
    EXPIRES_AT,
    TRANSACTION_CANCELED,
    Item,
    item_key,
    live,
    number,
    read_string,
    string,
)
from people.application.account_link import AccountLink
from people.application.ports.clock import Clock
from people.application.provisional_registration import ProvisionalRegistration
from people.domain.people_error import PeopleError
from people.domain.people_problem import PeopleProblem
from people.domain.problem_kind import ProblemKind

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef, TransactWriteItemTypeDef

TENANT_PREFIX: Final = "TENANT#"
PERSON_ID: Final = "personId"
NO_PERSON: Final = "-"


def _partition(tenant_id: str) -> str:
    return f"{TENANT_PREFIX}{tenant_id}"


def _person_key(tenant_id: str, person_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(_partition(tenant_id), f"PERSON#{person_id}")


def _link_key(tenant_id: str, account_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(_partition(tenant_id), f"ACCOUNT#{account_id}")


def _process_key(tenant_id: str, process_reference: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(_partition(tenant_id), f"PROCESS#{process_reference}")


def _error_code(error: ClientError) -> str:
    return str(error.response.get("Error", {}).get("Code", ""))


class DynamoDbPersonRepository:
    def __init__(self, client: DynamoDBClient, table_name: str, clock: Clock) -> None:
        self._client = client
        self._table = table_name
        self._clock = clock

    def find_link(self, tenant_id: str, account_id: str) -> AccountLink | None:
        link = self._get(_link_key(tenant_id, account_id))
        if link is None:
            return None
        person_id = read_string(link, PERSON_ID)
        person = self._get(_person_key(tenant_id, person_id))
        now = self._clock.now()
        return AccountLink(
            person_id=person_id,
            confirmed=EXPIRES_AT not in link,
            person_exists=live(person, now) and live(link, now),
        )

    def find_by_process(self, tenant_id: str, process_reference: str) -> str | None:
        process = self._get(_process_key(tenant_id, process_reference))
        if process is None or not live(process, self._clock.now()):
            return None
        return read_string(process, PERSON_ID)

    def register(self, registration: ProvisionalRegistration) -> bool:
        person = registration.person
        expires_at = number(registration.expires_at)
        link: TransactWriteItemTypeDef = {
            "Put": {
                "TableName": self._table,
                "Item": {
                    **_link_key(person.tenant_id, person.account_id),
                    PERSON_ID: string(person.person_id),
                    EXPIRES_AT: expires_at,
                },
                "ConditionExpression": "attribute_not_exists(pk) OR personId = :stale",
                "ExpressionAttributeValues": {":stale": string(registration.stale_person_id or NO_PERSON)},
            }
        }
        try:
            self._client.transact_write_items(
                TransactItems=[
                    {
                        "Put": {
                            "TableName": self._table,
                            "Item": {
                                **_person_key(person.tenant_id, person.person_id),
                                PERSON_ID: string(person.person_id),
                                "accountId": string(person.account_id),
                                "givenName": string(person.name.given_name),
                                "familyName": string(person.name.family_name),
                                EXPIRES_AT: expires_at,
                            },
                            "ConditionExpression": "attribute_not_exists(pk)",
                        }
                    },
                    link,
                    {
                        "Put": {
                            "TableName": self._table,
                            "Item": {
                                **_process_key(person.tenant_id, registration.process_reference),
                                PERSON_ID: string(person.person_id),
                                EXPIRES_AT: expires_at,
                            },
                            "ConditionExpression": "attribute_not_exists(pk)",
                        }
                    },
                ]
            )
        except ClientError as error:
            if _error_code(error) == TRANSACTION_CANCELED:
                return False
            raise
        return True

    def reference_existing(self, tenant_id: str, process_reference: str, person_id: str, expires_at: int) -> str:
        try:
            self._client.put_item(
                TableName=self._table,
                Item={
                    **_process_key(tenant_id, process_reference),
                    PERSON_ID: string(person_id),
                    EXPIRES_AT: number(expires_at),
                },
                ConditionExpression="attribute_not_exists(pk)",
            )
        except ClientError as error:
            if _error_code(error) != CONDITIONAL_CHECK_FAILED:
                raise
            return self.find_by_process(tenant_id, process_reference) or person_id
        return person_id

    def confirm(self, tenant_id: str, person_id: str, account_id: str) -> None:
        try:
            self._client.transact_write_items(
                TransactItems=[
                    {
                        "Update": {
                            "TableName": self._table,
                            "Key": _person_key(tenant_id, person_id),
                            "UpdateExpression": f"REMOVE {EXPIRES_AT}",
                            "ConditionExpression": "attribute_exists(pk) AND accountId = :account",
                            "ExpressionAttributeValues": {":account": string(account_id)},
                        }
                    },
                    {
                        "Update": {
                            "TableName": self._table,
                            "Key": _link_key(tenant_id, account_id),
                            "UpdateExpression": f"REMOVE {EXPIRES_AT}",
                            "ConditionExpression": "personId = :person",
                            "ExpressionAttributeValues": {":person": string(person_id)},
                        }
                    },
                ]
            )
        except ClientError as error:
            if _error_code(error) == TRANSACTION_CANCELED:
                raise PeopleError(PeopleProblem.REGISTRATION_NOT_FOUND, ProblemKind.NOT_FOUND) from error
            raise

    def _get(self, key: dict[str, AttributeValueTypeDef]) -> Item | None:
        return self._client.get_item(TableName=self._table, Key=key, ConsistentRead=True).get("Item")
