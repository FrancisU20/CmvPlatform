import argparse
import re
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Final

PUBLISHED_CONTRACT_PATTERN: Final = re.compile(r"^backend/.+\.v\d+\.schema\.json$")


def contract_violations(published: Mapping[str, bytes], current: Mapping[str, bytes]) -> list[str]:
    return sorted(path for path, content in published.items() if current.get(path) != content)


def published_contracts(reference: str) -> dict[str, bytes]:
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", reference], check=True, capture_output=True, text=True
    ).stdout
    paths = [path for path in listing.splitlines() if PUBLISHED_CONTRACT_PATTERN.match(path)]
    return {
        path: subprocess.run(["git", "show", f"{reference}:{path}"], check=True, capture_output=True).stdout
        for path in paths
    }


def current_contracts(paths: list[str]) -> dict[str, bytes]:
    return {path: Path(path).read_bytes() for path in paths if Path(path).is_file()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail when a contract already published on a reference changed.")
    parser.add_argument("--reference", required=True)
    arguments = parser.parse_args()
    published = published_contracts(arguments.reference)
    violations = contract_violations(published, current_contracts(list(published)))
    print("\n".join(f"Published contract changed or removed: {path}" for path in violations))
    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
