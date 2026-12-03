import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
LINT_IMPORTS = Path(sys.executable).parent / "lint-imports"
LAYERS = ("domain", "application", "adapters", "entrypoints")


def _write_module(path: Path, source: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source)


def _shadow_households(root: Path, domain_source: str) -> None:
    package = root / "households"
    sources = {
        package / "__init__.py": "",
        **{package / layer / "__init__.py": "" for layer in LAYERS},
        package / "domain" / "__init__.py": domain_source,
    }
    list(map(_write_module, sources, sources.values(), strict=True))


@pytest.mark.parametrize(
    ("domain_source", "broken_contract"),
    [
        ("from households import adapters\n", "Hexagonal layers inside each module BROKEN"),
        ("import people\n", "Business modules never import each other BROKEN"),
        ("import jsonschema\n", "Domain and application stay free of infrastructure and shared runtime packages"),
    ],
)
def test_lint_imports_repository_contracts_forbidden_import_fails(
    tmp_path: Path, domain_source: str, broken_contract: str
) -> None:
    shutil.copy(REPOSITORY_ROOT / "pyproject.toml", tmp_path / "pyproject.toml")
    _shadow_households(tmp_path, domain_source)

    completed = subprocess.run(
        [str(LINT_IMPORTS), "--config", str(tmp_path / "pyproject.toml"), "--no-cache"],
        cwd=tmp_path,
        env={"PYTHONPATH": str(tmp_path)},
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert broken_contract in completed.stdout
