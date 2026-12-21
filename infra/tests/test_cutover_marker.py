import os
import subprocess
from pathlib import Path

import pytest

MARKER_READER = Path(__file__).resolve().parents[1] / "deploy" / "read-cutover-marker.sh"
MISSING_STACK = (
    "An error occurred (ValidationError) when calling the DescribeStacks operation: "
    "Stack with id cmv-dev-app does not exist"
)
OTHER_VALIDATION = (
    "An error occurred (ValidationError) when calling the DescribeStacks operation: 1 validation error detected"
)
DENIED = "An error occurred (AccessDenied) when calling the DescribeStacks operation: not authorized"


@pytest.mark.parametrize(
    ("message", "exit_code", "marker"),
    [("false", 0, "false"), (MISSING_STACK, 254, "absent"), (OTHER_VALIDATION, 254, None), (DENIED, 254, None)],
)
def test_cutover_marker_reports_absence_only_for_a_missing_stack(
    tmp_path: Path, message: str, exit_code: int, marker: str | None
) -> None:
    redirect = " >&2" if exit_code else ""
    fake_cli = tmp_path / "aws"
    fake_cli.write_text(f"#!/bin/sh\necho '{message}'{redirect}\nexit {exit_code}\n")
    fake_cli.chmod(0o755)

    read = subprocess.run(
        ["bash", str(MARKER_READER)],
        capture_output=True,
        check=False,
        text=True,
        env={"PATH": f"{tmp_path}{os.pathsep}{os.defpath}"},
    )

    assert (read.stdout.strip() or None) == marker
    assert (read.returncode == 0) is (marker is not None)
