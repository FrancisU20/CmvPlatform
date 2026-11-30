import subprocess
import sys
from pathlib import Path

LINT_IMPORTS = Path(sys.executable).parent / "lint-imports"
FIXTURE_CONFIG = """
[importlinter]
root_package = synthetic_module

[importlinter:contract:layers]
name = Hexagonal layers
type = layers
layers =
    synthetic_module.adapters
    synthetic_module.domain
"""


def test_lint_imports_domain_importing_adapter_fails(tmp_path: Path) -> None:
    package = tmp_path / "synthetic_module"
    (package / "adapters").mkdir(parents=True)
    (package / "domain").mkdir()
    (package / "__init__.py").write_text("")
    (package / "adapters" / "__init__.py").write_text("")
    (package / "domain" / "__init__.py").write_text("from synthetic_module import adapters\n")
    (tmp_path / ".importlinter").write_text(FIXTURE_CONFIG)

    completed = subprocess.run(
        [str(LINT_IMPORTS), "--config", str(tmp_path / ".importlinter"), "--no-cache"],
        cwd=tmp_path,
        env={"PYTHONPATH": str(tmp_path)},
        check=False,
        capture_output=True,
        text=True,
    )

    assert completed.returncode != 0
    assert "BROKEN" in completed.stdout
