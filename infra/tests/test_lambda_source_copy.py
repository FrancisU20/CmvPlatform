from pathlib import Path

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.lambda_source_copy import copy_sources


def test_copy_sources_prod_excludes_simulator_and_caches(tmp_path: Path) -> None:
    module = tmp_path / "src/document_verification"
    (module / "adapters/simulated").mkdir(parents=True)
    (module / "adapters/__pycache__").mkdir(parents=True)
    (module / "adapters/simulated/simulated_holder_verifier.py").write_text("")
    (module / "adapters/__pycache__/ocr_reader.cpython-314.pyc").write_text("")
    (module / "adapters/ocr_reader.py").write_text("")
    shared = tmp_path / "src/observability"
    shared.mkdir()
    (shared / "log_field.py").write_text("")

    copy_sources((module, shared), tmp_path / "out", DeploymentEnvironment.PROD)

    packaged = sorted(path.relative_to(tmp_path / "out").as_posix() for path in (tmp_path / "out").rglob("*"))
    assert packaged == [
        "document_verification",
        "document_verification/adapters",
        "document_verification/adapters/ocr_reader.py",
        "observability",
        "observability/log_field.py",
    ]
