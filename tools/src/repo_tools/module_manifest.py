import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class ModuleManifest:
    name: str
    root: PurePosixPath
    consumes: frozenset[str]
    shared: bool

    @classmethod
    def load(cls, manifest_path: Path, repository_root: Path) -> ModuleManifest:
        content = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
        return cls(
            name=str(content["name"]),
            root=PurePosixPath(manifest_path.parent.relative_to(repository_root).as_posix()),
            consumes=frozenset(map(str, content.get("consumes", []))),
            shared=bool(content.get("shared", False)),
        )

    def owns(self, path: PurePosixPath) -> bool:
        return path.is_relative_to(self.root)

    def is_contract(self, path: PurePosixPath) -> bool:
        return path.is_relative_to(self.root / "contracts")
