from dataclasses import dataclass

from organizations.domain.site_status import SiteStatus


@dataclass(frozen=True)
class Site:
    site_id: str
    tenant_id: str
    display_name: str
    status: SiteStatus

    @property
    def active(self) -> bool:
        return self.status is SiteStatus.ACTIVE
