import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class RelaySettings:
    region: str
    queue_url: str

    @classmethod
    def from_environment(cls, variables: Mapping[str, str] = os.environ) -> RelaySettings:
        return cls(region=variables["AWS_REGION"], queue_url=variables["PROCESS_QUEUE_URL"])
