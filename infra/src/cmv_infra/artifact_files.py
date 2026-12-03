from pathlib import Path, PurePosixPath
from typing import Final

from cmv_infra.deployment_environment import DeploymentEnvironment

SIMULATED_PART: Final = "simulated"
CACHE_PART: Final = "__pycache__"
SOURCE_PATTERN: Final = "*.py"


def artifact_files(source_root: Path, environment: DeploymentEnvironment) -> tuple[PurePosixPath, ...]:
    excluded = {CACHE_PART} | ({SIMULATED_PART} if environment is not DeploymentEnvironment.DEV else set())
    relative = (PurePosixPath(path.relative_to(source_root).as_posix()) for path in source_root.rglob(SOURCE_PATTERN))
    return tuple(sorted(path for path in relative if excluded.isdisjoint(path.parts)))
