from typing import Protocol

from organizations.application.process_trace import ProcessTrace
from organizations.domain.enrollment import Enrollment


class PeopleRegistry(Protocol):
    def register(self, enrollment: Enrollment, trace: ProcessTrace) -> str: ...

    def confirm(self, enrollment: Enrollment, trace: ProcessTrace) -> None: ...
