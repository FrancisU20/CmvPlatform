from pathlib import Path

from repo_tools.bundle_imports import missing_imports

SOURCE = """
from typing import TYPE_CHECKING

import jwt
from absent_runtime_dependency import Client

if TYPE_CHECKING:
    from mypy_boto3_ssm.client import SSMClient

from app_bff.domain import value
"""


def test_missing_imports_bundle_reports_only_absent_runtime_dependencies(tmp_path: Path) -> None:
    (tmp_path / "app_bff").mkdir()
    (tmp_path / "app_bff/handler.py").write_text(SOURCE)
    (tmp_path / "jwt").mkdir()

    assert missing_imports(tmp_path, ("app_bff",)) == {"absent_runtime_dependency"}
