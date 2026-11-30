import argparse
import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from typing import Final

from repo_tools.module_catalog import ModuleCatalog

TESTS_DIRECTORY: Final = "tests"


def affected_by(catalog: ModuleCatalog, path: PurePosixPath) -> frozenset[str]:
    owner = catalog.owner_of(path)
    if owner is None:
        return catalog.names()
    if owner.shared or owner.is_contract(path):
        return frozenset({owner.name}) | catalog.consumers_of(owner.name)
    return frozenset({owner.name})


def affected_modules(catalog: ModuleCatalog, changed_paths: Iterable[PurePosixPath]) -> frozenset[str]:
    return frozenset().union(*(affected_by(catalog, path) for path in changed_paths))


def changed_paths(base_ref: str) -> list[PurePosixPath]:
    output = subprocess.run(
        ["git", "diff", "--name-only", f"{base_ref}...HEAD"], check=True, capture_output=True, text=True
    ).stdout
    return [PurePosixPath(line) for line in output.splitlines() if line]


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the test directories of modules affected by a change.")
    parser.add_argument("--base", required=True)
    arguments = parser.parse_args()
    catalog = ModuleCatalog.discover(Path.cwd())
    names = affected_modules(catalog, changed_paths(arguments.base))
    directories = (catalog.manifest(name).root / TESTS_DIRECTORY for name in names)
    print(" ".join(sorted(str(directory) for directory in directories if Path(directory).is_dir())))


if __name__ == "__main__":
    main()
