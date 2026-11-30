from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LambdaPackage:
    project: str
    handler: str
    source_roots: tuple[Path, ...]
