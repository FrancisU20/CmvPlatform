from pathlib import Path
from typing import Final

from cmv_infra.lambda_package import LambdaPackage

APP_BFF_PACKAGE: Final = LambdaPackage(
    project="cmv-app-bff",
    handler="app_bff.entrypoints.handler.lambda_handler",
    source_roots=(
        Path("backend/app_bff/src/app_bff"),
        Path("backend/observability/src/observability"),
        Path("backend/messaging/src/messaging"),
    ),
)
