import subprocess
from pathlib import Path

import pytest

PHASE_GUARD = Path(__file__).resolve().parents[1] / "deploy" / "verify-identity-phase.sh"
APP_STACK = "cmv-dev-app"
RELEASE_STACKS = "cmv-dev-identity cmv-dev-app"


@pytest.mark.parametrize(
    ("phase", "marker", "stacks", "allowed"),
    [
        ("prepare", "None", RELEASE_STACKS, False),
        ("prepare", "paused", RELEASE_STACKS, False),
        ("prepare", "false", RELEASE_STACKS, False),
        ("activate", "true", RELEASE_STACKS, True),
        ("activate", "paused", RELEASE_STACKS, False),
        ("activate", "true", APP_STACK, False),
        ("activate", "absent", RELEASE_STACKS, True),
        ("activate", "absent", APP_STACK, False),
        ("activate", "None", RELEASE_STACKS, False),
        ("restore", "absent", RELEASE_STACKS, False),
        ("pause", "false", APP_STACK, False),
        ("pause", "paused", APP_STACK, False),
        ("pause", "false", RELEASE_STACKS, False),
        ("restore", "false", RELEASE_STACKS, False),
        ("restore", "paused", RELEASE_STACKS, False),
        ("restore", "paused", "cmv-dev-data", False),
        ("restore", "None", RELEASE_STACKS, False),
    ],
)
def test_identity_phase_guard_requires_safe_predecessor(phase: str, marker: str, stacks: str, allowed: bool) -> None:
    checked = subprocess.run(["bash", str(PHASE_GUARD), phase, marker, stacks], capture_output=True, check=False)

    assert (checked.returncode == 0) is allowed, checked.stderr
