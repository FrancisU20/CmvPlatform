from dataclasses import dataclass

from organizations.application.enrollment_view import EnrollmentView


@dataclass(frozen=True)
class EnrollmentReply:
    accepted: bool
    view: EnrollmentView
