import re
import subprocess
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SEPARATORS = re.compile(r"[^a-z0-9]")
FORBIDDEN_REFERENCES = (
    "codelabsemail",
    "codelabsleadintake",
    "codelabsweb",
    "codelabsbusiness",
    "codelabsagentverse",
    "codelabsecuador",
    "curvepilates",
    "francisu20",
)


def _normalized(path: Path) -> str:
    return SEPARATORS.sub("", path.read_text(errors="ignore").lower())


def test_repository_files_never_reference_other_codelabs_components() -> None:
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    paths = [REPOSITORY_ROOT / line for line in listing.splitlines() if line and Path(line).name != Path(__file__).name]
    offending = [
        str(path.relative_to(REPOSITORY_ROOT))
        for path in paths
        if path.is_file() and any(reference in _normalized(path) for reference in FORBIDDEN_REFERENCES)
    ]

    assert offending == []
