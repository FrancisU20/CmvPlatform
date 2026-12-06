from dataclasses import dataclass

from organizations.application.get_enrollment_options import GetEnrollmentOptions
from organizations.application.get_my_enrollment import GetMyEnrollment
from organizations.application.resolve_membership_context import ResolveMembershipContext
from organizations.application.start_enrollment import StartEnrollment


@dataclass(frozen=True)
class OrganizationsServices:
    get_enrollment_options: GetEnrollmentOptions
    start_enrollment: StartEnrollment
    get_my_enrollment: GetMyEnrollment
    resolve_membership_context: ResolveMembershipContext
