import shutil
from pathlib import Path, PurePosixPath

from cmv_infra.artifact_files import artifact_files
from cmv_infra.deployment_environment import DeploymentEnvironment


def _copy_tree(source_root: Path, destination: Path, environment: DeploymentEnvironment) -> None:
    allowed = set(artifact_files(source_root, environment))
    allowed_directories = {parent for path in allowed for parent in path.parents}

    def ignored(directory: str, names: list[str]) -> set[str]:
        relative = PurePosixPath(Path(directory).relative_to(source_root).as_posix())
        return {name for name in names if relative / name not in allowed and relative / name not in allowed_directories}

    shutil.copytree(source_root, destination / source_root.name, ignore=ignored, dirs_exist_ok=True)


def copy_sources(source_roots: tuple[Path, ...], destination: Path, environment: DeploymentEnvironment) -> None:
    if not source_roots:
        return
    first, *remaining = source_roots
    _copy_tree(first, destination, environment)
    copy_sources(tuple(remaining), destination, environment)
