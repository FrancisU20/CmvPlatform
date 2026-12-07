from enum import StrEnum


class IdentityOperation(StrEnum):
    REGISTER = "register"
    CONFIRM = "confirm"
    RESEND = "resend"
    LOGIN = "login"
    REQUEST_RECOVERY = "forgot-password"
    COMPLETE_RECOVERY = "reset-password"

    @property
    def requests_delivery(self) -> bool:
        return self in {self.REGISTER, self.RESEND, self.REQUEST_RECOVERY}
