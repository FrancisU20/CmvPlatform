from typing import Final

from organizations.application.enrollment_reply import EnrollmentReply
from organizations.application.enrollment_start import EnrollmentStart
from organizations.application.enrollment_view import EnrollmentView
from organizations.application.idempotency_scope import IdempotencyScope
from organizations.application.ports.clock import Clock
from organizations.application.ports.enrollment_repository import EnrollmentRepository
from organizations.application.ports.tenant_directory import TenantDirectory
from organizations.application.start_enrollment_command import StartEnrollmentCommand
from organizations.application.stored_reply import StoredReply
from organizations.domain.enrollment import Enrollment
from organizations.domain.enrollment_status import EnrollmentStatus
from organizations.domain.organizations_error import OrganizationsError, site_not_found, tenant_not_found
from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind
from organizations.domain.process_reference import process_reference

OPERATION: Final = "StartEnrollment"
MAX_ATTEMPTS: Final = 3


class StartEnrollment:
    def __init__(self, tenants: TenantDirectory, enrollments: EnrollmentRepository, clock: Clock) -> None:
        self._tenants = tenants
        self._enrollments = enrollments
        self._clock = clock

    def execute(self, command: StartEnrollmentCommand) -> EnrollmentReply:
        scope = IdempotencyScope(command.tenant_id, command.account_id, OPERATION, command.idempotency_key)
        return self._attempt(command, scope, MAX_ATTEMPTS)

    def _attempt(self, command: StartEnrollmentCommand, scope: IdempotencyScope, remaining: int) -> EnrollmentReply:
        if remaining == 0:
            raise OrganizationsError(OrganizationsProblem.ENROLLMENT_CONFLICT, ProblemKind.CONFLICT)
        stored = self._enrollments.find_reply(scope)
        if stored is not None:
            return _replay(stored, command.fingerprint)
        self._require_open(command)
        existing = self._enrollments.find(command.tenant_id, command.account_id)
        if existing is not None and existing.open:
            return self._remember(command, scope, existing, remaining)
        enrollment = Enrollment(
            tenant_id=command.tenant_id,
            account_id=command.account_id,
            process_reference=process_reference(
                command.tenant_id, command.account_id, OPERATION, command.idempotency_key
            ),
            primary_site_id=command.primary_site_id,
            status=EnrollmentStatus.PENDING,
            applicant=command.applicant,
            person_id=None,
            rejection=None,
        )
        reply = EnrollmentReply(accepted=True, view=EnrollmentView.of(enrollment))
        start = EnrollmentStart(
            enrollment, scope, StoredReply(command.fingerprint, reply), command.trace, self._clock.now()
        )
        if self._enrollments.start(start):
            return reply
        return self._attempt(command, scope, remaining - 1)

    def _require_open(self, command: StartEnrollmentCommand) -> None:
        tenant = self._tenants.find_tenant(command.tenant_id)
        if tenant is None or not tenant.accepts_enrollment:
            raise tenant_not_found()
        site = self._tenants.find_site(command.tenant_id, command.primary_site_id)
        if site is None or not site.active:
            raise site_not_found()

    def _remember(
        self, command: StartEnrollmentCommand, scope: IdempotencyScope, existing: Enrollment, remaining: int
    ) -> EnrollmentReply:
        reply = EnrollmentReply(accepted=False, view=EnrollmentView.of(existing))
        if self._enrollments.remember(scope, StoredReply(command.fingerprint, reply), self._clock.now()):
            return reply
        return self._attempt(command, scope, remaining - 1)


def _replay(stored: StoredReply, fingerprint: str) -> EnrollmentReply:
    if stored.fingerprint != fingerprint:
        raise OrganizationsError(OrganizationsProblem.IDEMPOTENCY_KEY_REUSED, ProblemKind.CONFLICT)
    return stored.reply
