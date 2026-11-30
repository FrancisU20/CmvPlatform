import subprocess
import tempfile
from pathlib import Path
from typing import Final

import jsii
from aws_cdk import ILocalBundling

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.lambda_package import LambdaPackage
from cmv_infra.lambda_source_copy import copy_sources

LAMBDA_PYTHON_VERSION: Final = "3.14"
LAMBDA_PLATFORM: Final = "aarch64-manylinux_2_28"


@jsii.implements(ILocalBundling)
class UvLocalBundling:
    def __init__(self, package: LambdaPackage, environment: DeploymentEnvironment, repository_root: Path) -> None:
        self._package = package
        self._environment = environment
        self._root = repository_root

    def try_bundle(self, output_dir: str, *_: object, **__: object) -> bool:
        output = Path(output_dir)
        with tempfile.TemporaryDirectory() as workspace:
            requirements = Path(workspace) / "requirements.txt"
            self._run(
                "uv",
                "export",
                "--frozen",
                "--no-dev",
                "--no-emit-workspace",
                "--package",
                self._package.project,
                "--format",
                "requirements-txt",
                "--output-file",
                str(requirements),
            )
            self._run(
                "uv",
                "pip",
                "install",
                "--target",
                str(output),
                "--no-deps",
                "--require-hashes",
                "--python-version",
                LAMBDA_PYTHON_VERSION,
                "--python-platform",
                LAMBDA_PLATFORM,
                "--only-binary",
                ":all:",
                "--requirement",
                str(requirements),
            )
        copy_sources(tuple(self._root / root for root in self._package.source_roots), output, self._environment)
        return True

    def _run(self, *command: str) -> None:
        subprocess.run(command, cwd=self._root, check=True, capture_output=True)
