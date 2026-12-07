from dataclasses import dataclass

from organizations.application.enrollment_reply import EnrollmentReply


@dataclass(frozen=True)
class StoredReply:
    fingerprint: str
    reply: EnrollmentReply
