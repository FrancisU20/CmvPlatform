from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from cmv_infra.lambda_package import LambdaPackage


@dataclass(frozen=True)
class ModuleFunctionSpec:
    component: str
    package: LambdaPackage
    asset_root: Path
    environment: Mapping[str, str] = field(default_factory=dict)
    memory_mb: int = 512
    timeout_seconds: int = 10
