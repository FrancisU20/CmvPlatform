from collections.abc import Callable
from dataclasses import dataclass, field

from organizations.application.people_rejected_error import PeopleRejectedError
from organizations.application.people_unavailable_error import PeopleUnavailableError
from organizations.application.process_trace import ProcessTrace
from organizations.domain.enrollment import Enrollment


@dataclass
class FakePeopleRegistry:
    unavailable: bool = False
    rejected: bool = False
    confirmation_rejected: bool = False
    registered: dict[str, str] = field(default_factory=dict)
    confirmed: set[str] = field(default_factory=set)
    after_register: Callable[[], None] | None = None

    def register(self, enrollment: Enrollment, trace: ProcessTrace) -> str:
        if self.unavailable:
            raise PeopleUnavailableError
        if self.rejected:
            raise PeopleRejectedError("REGISTRATION_CONFLICT")
        person_id = self.registered.setdefault(
            enrollment.account_id, f"6f1b8d0e-0000-4000-8000-{len(self.registered) + 1:012d}"
        )
        if self.after_register is not None:
            self.after_register()
        return person_id

    def confirm(self, enrollment: Enrollment, trace: ProcessTrace) -> None:
        if self.unavailable:
            raise PeopleUnavailableError
        if self.confirmation_rejected:
            raise PeopleRejectedError("REGISTRATION_NOT_FOUND")
        self.confirmed.add(self.registered[enrollment.account_id])
