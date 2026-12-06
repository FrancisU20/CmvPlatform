import json
import uuid
from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from organizations.adapters.dynamodb_item import (
    CONDITION_FAILED_REASON,
    EXPIRES_AT,
    TRANSACTION_CANCELED,
    Item,
    item_key,
    number,
    read_optional,
    read_string,
    string,
    tenant_partition,
)
from organizations.adapters.dynamodb_membership_directory import membership_key
from organizations.adapters.dynamodb_tenant_directory import site_key, tenant_key
from organizations.adapters.outbox_item import domain_event, outbox_put
from organizations.application.enrollment_reply import EnrollmentReply
from organizations.application.enrollment_start import EnrollmentStart
from organizations.application.enrollment_view import EnrollmentView
from organizations.application.idempotency_scope import IdempotencyScope
from organizations.application.membership_creation import MembershipCreation
from organizations.application.ports.clock import Clock
from organizations.application.stored_reply import StoredReply
from organizations.domain.applicant_name import ApplicantName
from organizations.domain.enrollment import Enrollment
from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.enrollment_retention import OPEN_ENROLLMENT_RETENTION_SECONDS
from organizations.domain.enrollment_status import EnrollmentStatus
from organizations.domain.membership_status import MembershipStatus
from organizations.domain.public_enrollment_status import PublicEnrollmentStatus
from organizations.domain.rejection_reason import RejectionReason
from organizations.domain.site_status import SiteStatus
from organizations.domain.tenant_lifecycle import TenantLifecycle

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef, TransactWriteItemTypeDef

ENROLLMENT_PREFIX: Final = "ENROLLMENT#"
IDEMPOTENCY_PREFIX: Final = "IDEMPOTENCY#"
AUDIT_PREFIX: Final = "AUDIT#"
IDEMPOTENCY_RETENTION_SECONDS: Final = 24 * 60 * 60
ENROLLMENT_REQUESTED: Final = "EnrollmentRequested"
STATUS: Final = "enrollmentStatus"
SAME_PROCESS: Final = "processReference = :reference"
CONTEXT_CHECKS: Final = frozenset({0, 1})
CLOSE_ENROLLMENT: Final = f"REMOVE givenName, familyName, {EXPIRES_AT}"
MEMBERSHIP_STATUS: Final = "membershipStatus"


def enrollment_key(tenant_id: str, account_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(tenant_partition(tenant_id), f"{ENROLLMENT_PREFIX}{account_id}")


def _reply_key(scope: IdempotencyScope) -> dict[str, AttributeValueTypeDef]:
    return item_key(
        tenant_partition(scope.tenant_id), f"{IDEMPOTENCY_PREFIX}{scope.account_id}#{scope.operation}#{scope.key}"
    )


def _expired(item: Item, now: int) -> bool:
    expires_at = item.get(EXPIRES_AT)
    return expires_at is not None and int(expires_at["N"]) <= now


def _enrollment(item: Item) -> Enrollment:
    given = read_optional(item, "givenName")
    family = read_optional(item, "familyName")
    rejection = read_optional(item, "rejection")
    return Enrollment(
        tenant_id=read_string(item, "tenantId"),
        account_id=read_string(item, "accountId"),
        process_reference=read_string(item, "processReference"),
        primary_site_id=read_string(item, "primarySiteId"),
        status=EnrollmentStatus(read_string(item, STATUS)),
        applicant=ApplicantName(given, family) if given and family else None,
        person_id=read_optional(item, "personId"),
        rejection=RejectionReason(rejection) if rejection else None,
    )


def _stored(item: Item) -> StoredReply:
    view = json.loads(read_string(item, "view"))
    reason = view.get("reason")
    return StoredReply(
        fingerprint=read_string(item, "fingerprint"),
        reply=EnrollmentReply(
            accepted=item["accepted"]["BOOL"],
            view=EnrollmentView(
                tenant_id=str(view["tenantId"]),
                status=PublicEnrollmentStatus(view["status"]),
                reason=RejectionReason(reason) if reason else None,
            ),
        ),
    )


def _view_json(view: EnrollmentView) -> str:
    reason = view.reason.value if view.reason else None
    return json.dumps({"tenantId": view.tenant_id, "status": view.status.value, "reason": reason})


def _canceled_indexes(error: ClientError) -> frozenset[int]:
    reasons = error.response.get("CancellationReasons", [])
    return frozenset(index for index, reason in enumerate(reasons) if reason.get("Code") == CONDITION_FAILED_REASON)


def _error_code(error: ClientError) -> str:
    return str(error.response.get("Error", {}).get("Code", ""))


class DynamoDbEnrollmentRepository:
    def __init__(self, client: DynamoDBClient, table_name: str, clock: Clock) -> None:
        self._client = client
        self._table = table_name
        self._clock = clock

    def find(self, tenant_id: str, account_id: str) -> Enrollment | None:
        item = self._client.get_item(
            TableName=self._table, Key=enrollment_key(tenant_id, account_id), ConsistentRead=True
        ).get("Item")
        if item is None or _expired(item, self._clock.now()):
            return None
        return _enrollment(item)

    def find_reply(self, scope: IdempotencyScope) -> StoredReply | None:
        item = self._client.get_item(TableName=self._table, Key=_reply_key(scope), ConsistentRead=True).get("Item")
        return None if item is None else _stored(item)

    def start(self, start: EnrollmentStart) -> bool:
        enrollment = start.enrollment
        applicant = enrollment.applicant
        if applicant is None:
            raise ValueError("a started enrollment carries the applicant name")
        event = domain_event(
            ENROLLMENT_REQUESTED,
            enrollment.tenant_id,
            {
                "tenantId": enrollment.tenant_id,
                "accountId": enrollment.account_id,
                "processReference": enrollment.process_reference,
            },
            start.trace,
            start.now,
        )
        return self._transact(
            [
                self._tenant_accepts(enrollment.tenant_id),
                self._site_active(enrollment),
                {
                    "Put": {
                        "TableName": self._table,
                        "Item": {
                            **enrollment_key(enrollment.tenant_id, enrollment.account_id),
                            "tenantId": string(enrollment.tenant_id),
                            "accountId": string(enrollment.account_id),
                            "processReference": string(enrollment.process_reference),
                            "primarySiteId": string(enrollment.primary_site_id),
                            STATUS: string(enrollment.status.value),
                            "givenName": string(applicant.given_name),
                            "familyName": string(applicant.family_name),
                            EXPIRES_AT: number(start.now + OPEN_ENROLLMENT_RETENTION_SECONDS),
                        },
                        "ConditionExpression": (
                            f"attribute_not_exists(pk) OR {STATUS} = :rejected OR {EXPIRES_AT} <= :now"
                        ),
                        "ExpressionAttributeValues": {
                            ":rejected": string(EnrollmentStatus.REJECTED.value),
                            ":now": number(start.now),
                        },
                    }
                },
                self._reply_put(start.scope, start.stored, start.now),
                outbox_put(self._table, event, start.now),
                self._audit(enrollment, "EnrollmentStarted", start.now),
            ]
        )

    def remember(self, scope: IdempotencyScope, stored: StoredReply, now: int) -> bool:
        return self._transact([self._reply_put(scope, stored, now)])

    def record_person(self, enrollment: Enrollment, person_id: str) -> bool:
        return self._update(
            enrollment,
            f"SET {STATUS} = :next, personId = :person",
            EnrollmentStatus.PENDING,
            {
                ":next": string(EnrollmentStatus.PERSON_REGISTERED.value),
                ":person": string(person_id),
            },
        )

    def create_membership(self, enrollment: Enrollment, now: int) -> MembershipCreation:
        if enrollment.person_id is None:
            raise ValueError("a membership needs the registered person")
        try:
            self._client.transact_write_items(
                TransactItems=[
                    {
                        "ConditionCheck": {
                            "TableName": self._table,
                            "Key": tenant_key(enrollment.tenant_id),
                            "ConditionExpression": "lifecycle = :active",
                            "ExpressionAttributeValues": {":active": string(TenantLifecycle.ACTIVE.value)},
                        }
                    },
                    self._site_active(enrollment),
                    {
                        "Put": {
                            "TableName": self._table,
                            "Item": {
                                **membership_key(enrollment.tenant_id, enrollment.person_id),
                                "accountId": string(enrollment.account_id),
                                MEMBERSHIP_STATUS: string(MembershipStatus.PENDING.value),
                                "primarySiteId": string(enrollment.primary_site_id),
                            },
                            "ConditionExpression": (
                                f"attribute_not_exists(pk) OR {MEMBERSHIP_STATUS} = :withdrawn"
                                f" OR ({MEMBERSHIP_STATUS} = :pending AND accountId = :account)"
                            ),
                            "ExpressionAttributeValues": {
                                ":withdrawn": string(MembershipStatus.WITHDRAWN.value),
                                ":pending": string(MembershipStatus.PENDING.value),
                                ":account": string(enrollment.account_id),
                            },
                        }
                    },
                    self._transition(
                        enrollment,
                        f"SET {STATUS} = :next",
                        EnrollmentStatus.PERSON_REGISTERED,
                        {":next": string(EnrollmentStatus.MEMBERSHIP_CREATED.value)},
                    ),
                    self._audit(enrollment, "MembershipCreated", now),
                ]
            )
        except ClientError as error:
            if _error_code(error) != TRANSACTION_CANCELED:
                raise
            if _canceled_indexes(error) & CONTEXT_CHECKS:
                return MembershipCreation.TENANT_NOT_ACCEPTING
            return MembershipCreation.STALE
        return MembershipCreation.CREATED

    def complete(self, enrollment: Enrollment) -> bool:
        return self._update(
            enrollment,
            f"SET {STATUS} = :next {CLOSE_ENROLLMENT}",
            EnrollmentStatus.MEMBERSHIP_CREATED,
            {":next": string(EnrollmentStatus.COMPLETED.value)},
        )

    def reject(self, enrollment: Enrollment, reason: RejectionReason) -> bool:
        rejection = self._transition(
            enrollment,
            f"SET {STATUS} = :next, rejection = :reason {CLOSE_ENROLLMENT}",
            enrollment.status,
            {":next": string(EnrollmentStatus.REJECTED.value), ":reason": string(reason.value)},
        )
        return self._transact([rejection, *self._withdrawal(enrollment)])

    def _withdrawal(self, enrollment: Enrollment) -> tuple[TransactWriteItemTypeDef, ...]:
        if enrollment.status is not EnrollmentStatus.MEMBERSHIP_CREATED or enrollment.person_id is None:
            return ()
        return (
            {
                "Update": {
                    "TableName": self._table,
                    "Key": membership_key(enrollment.tenant_id, enrollment.person_id),
                    "UpdateExpression": f"SET {MEMBERSHIP_STATUS} = :withdrawn",
                    "ConditionExpression": "attribute_exists(pk)",
                    "ExpressionAttributeValues": {":withdrawn": string(MembershipStatus.WITHDRAWN.value)},
                }
            },
        )

    def _tenant_accepts(self, tenant_id: str) -> TransactWriteItemTypeDef:
        return {
            "ConditionCheck": {
                "TableName": self._table,
                "Key": tenant_key(tenant_id),
                "ConditionExpression": "lifecycle = :active AND enrollmentPolicy = :open",
                "ExpressionAttributeValues": {
                    ":active": string(TenantLifecycle.ACTIVE.value),
                    ":open": string(EnrollmentPolicy.OPEN.value),
                },
            }
        }

    def _site_active(self, enrollment: Enrollment) -> TransactWriteItemTypeDef:
        return {
            "ConditionCheck": {
                "TableName": self._table,
                "Key": site_key(enrollment.tenant_id, enrollment.primary_site_id),
                "ConditionExpression": "siteStatus = :active",
                "ExpressionAttributeValues": {":active": string(SiteStatus.ACTIVE.value)},
            }
        }

    def _reply_put(self, scope: IdempotencyScope, stored: StoredReply, now: int) -> TransactWriteItemTypeDef:
        return {
            "Put": {
                "TableName": self._table,
                "Item": {
                    **_reply_key(scope),
                    "fingerprint": string(stored.fingerprint),
                    "accepted": {"BOOL": stored.reply.accepted},
                    "view": string(_view_json(stored.reply.view)),
                    EXPIRES_AT: number(now + IDEMPOTENCY_RETENTION_SECONDS),
                },
                "ConditionExpression": "attribute_not_exists(pk)",
            }
        }

    def _audit(self, enrollment: Enrollment, action: str, now: int) -> TransactWriteItemTypeDef:
        return {
            "Put": {
                "TableName": self._table,
                "Item": {
                    **item_key(tenant_partition(enrollment.tenant_id), f"{AUDIT_PREFIX}{now}#{uuid.uuid4()}"),
                    "action": string(action),
                    "accountId": string(enrollment.account_id),
                    "processReference": string(enrollment.process_reference),
                },
            }
        }

    def _transition(
        self,
        enrollment: Enrollment,
        update: str,
        expected: EnrollmentStatus,
        values: dict[str, AttributeValueTypeDef],
    ) -> TransactWriteItemTypeDef:
        return {
            "Update": {
                "TableName": self._table,
                "Key": enrollment_key(enrollment.tenant_id, enrollment.account_id),
                "UpdateExpression": update,
                "ConditionExpression": f"{STATUS} = :expected AND {SAME_PROCESS}",
                "ExpressionAttributeValues": {
                    **values,
                    ":expected": string(expected.value),
                    ":reference": string(enrollment.process_reference),
                },
            }
        }

    def _update(
        self,
        enrollment: Enrollment,
        update: str,
        expected: EnrollmentStatus,
        values: dict[str, AttributeValueTypeDef],
    ) -> bool:
        return self._transact([self._transition(enrollment, update, expected, values)])

    def _transact(self, items: list[TransactWriteItemTypeDef]) -> bool:
        try:
            self._client.transact_write_items(TransactItems=items)
        except ClientError as error:
            if _error_code(error) == TRANSACTION_CANCELED:
                return False
            raise
        return True
