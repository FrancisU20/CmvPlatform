import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class OrganizationsSettings:
    environment: str
    region: str
    table_name: str

    @classmethod
    def from_environment(cls, variables: Mapping[str, str] = os.environ) -> OrganizationsSettings:
        return cls(
            environment=variables["ENVIRONMENT"], region=variables["AWS_REGION"], table_name=variables["TABLE_NAME"]
        )
