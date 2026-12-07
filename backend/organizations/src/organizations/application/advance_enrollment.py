from collections.abc import Callable, Mapping
from typing import Final

from organizations.application.enrollment_stalled_error import EnrollmentStalledError
from organizations.application.enrollment_step import EnrollmentStep
from organizations.application.membership_creation import MembershipCreation
from organizations.application.people_rejected_error import PeopleRejectedError
from organizations.application.ports.clock import Clock
from organizations.application.ports.enrollment_repository import EnrollmentRepository
from organizations.application.ports.people_registry import PeopleRegistry
from organizations.application.process_trace import ProcessTrace
from organizations.domain.enrollment import Enrollment
from organizations.domain.enrollment_status import EnrollmentStatus
from organizations.domain.rejection_reason import RejectionReason

MAX_TRANSITIONS: Final = 4
REGISTRATION_NOT_FOUND: Final = "REGISTRATION_NOT_FOUND"

type StepHandler = Callable[[Enrollment, ProcessTrace], None]


class AdvanceEnrollment:
    def __init__(self, enrollments: EnrollmentRepository, people: PeopleRegistry, clock: Clock) -> None:
        self._enrollments = enrollments
        self._people = people
        self._clock = clock
        self._steps: Mapping[EnrollmentStatus, StepHandler] = {
            EnrollmentStatus.PENDING: self._register_person,
            EnrollmentStatus.PERSON_REGISTERED: self._create_membership,
            EnrollmentStatus.MEMBERSHIP_CREATED: self._complete,
        }

    def execute(self, step: EnrollmentStep, trace: ProcessTrace) -> None:
        self._advance(step, trace, MAX_TRANSITIONS)

    def _advance(self, step: EnrollmentStep, trace: ProcessTrace, remaining: int) -> None:
        enrollment = self._enrollments.find(step.tenant_id, step.account_id)
        if enrollment is None or enrollment.process_reference != step.process_reference:
            return
        handler = self._steps.get(enrollment.status)
        if handler is None:
            return
        if remaining == 0:
            raise EnrollmentStalledError(step.process_reference)
        handler(enrollment, trace)
        self._advance(step, trace, remaining - 1)

    def _register_person(self, enrollment: Enrollment, trace: ProcessTrace) -> None:
        try:
            person_id = self._people.register(enrollment, trace)
        except PeopleRejectedError:
            self._enrollments.reject(enrollment, RejectionReason.PERSON_REJECTED)
            return
        self._enrollments.record_person(enrollment, person_id)

    def _create_membership(self, enrollment: Enrollment, trace: ProcessTrace) -> None:
        created = self._enrollments.create_membership(enrollment, self._clock.now())
        if created is MembershipCreation.TENANT_NOT_ACCEPTING:
            self._enrollments.reject(enrollment, RejectionReason.TENANT_NOT_ACCEPTING)

    def _complete(self, enrollment: Enrollment, trace: ProcessTrace) -> None:
        try:
            self._people.confirm(enrollment, trace)
        except PeopleRejectedError as error:
            if error.code != REGISTRATION_NOT_FOUND:
                raise
            self._enrollments.reject(enrollment, RejectionReason.PERSON_REJECTED)
            return
        self._enrollments.complete(enrollment)
