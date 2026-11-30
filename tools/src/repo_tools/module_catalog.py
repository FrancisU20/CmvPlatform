from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final

from repo_tools.module_manifest import ModuleManifest

MANIFEST_NAME: Final = "module.toml"
BACKEND_DIRECTORY: Final = "backend"


@dataclass(frozen=True)
class ModuleCatalog:
    manifests: tuple[ModuleManifest, ...]

    @classmethod
    def discover(cls, repository_root: Path) -> ModuleCatalog:
        paths = sorted((repository_root / BACKEND_DIRECTORY).rglob(MANIFEST_NAME))
        return cls(tuple(ModuleManifest.load(path, repository_root) for path in paths))

    def names(self) -> frozenset[str]:
        return frozenset(manifest.name for manifest in self.manifests)

    def owner_of(self, path: PurePosixPath) -> ModuleManifest | None:
        owners = [manifest for manifest in self.manifests if manifest.owns(path)]
        return max(owners, key=lambda manifest: len(manifest.root.parts), default=None)

    def consumers_of(self, name: str) -> frozenset[str]:
        return frozenset(manifest.name for manifest in self.manifests if name in manifest.consumes)

    def manifest(self, name: str) -> ModuleManifest:
        return next(manifest for manifest in self.manifests if manifest.name == name)
