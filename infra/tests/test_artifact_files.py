from pathlib import Path, PurePosixPath

import pytest
from cmv_infra.artifact_files import artifact_files
from cmv_infra.deployment_environment import DeploymentEnvironment

SIMULATED_FILE = PurePosixPath("document_verification/adapters/simulated/simulated_holder_verifier.py")


@pytest.mark.parametrize(
    ("environment", "includes_simulator"), [(DeploymentEnvironment.DEV, True), (DeploymentEnvironment.PROD, False)]
)
def test_artifact_files_simulator_only_packaged_for_dev(
    tmp_path: Path, environment: DeploymentEnvironment, includes_simulator: bool
) -> None:
    (tmp_path / SIMULATED_FILE).parent.mkdir(parents=True)
    (tmp_path / SIMULATED_FILE).write_text("")
    (tmp_path / "document_verification/adapters/ocr_reader.py").write_text("")

    files = artifact_files(tmp_path, environment)

    assert (SIMULATED_FILE in files) is includes_simulator
    assert PurePosixPath("document_verification/adapters/ocr_reader.py") in files
