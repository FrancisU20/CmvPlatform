import argparse
import ast
import sys
from pathlib import Path
from typing import Final

TYPE_CHECKING_FLAG: Final = "TYPE_CHECKING"
ASSET_PATTERN: Final = "asset.*"


def _guarded_by_type_checking(node: ast.AST) -> bool:
    return isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == TYPE_CHECKING_FLAG


def _own_imports(node: ast.AST) -> frozenset[str]:
    if isinstance(node, ast.Import):
        return frozenset(alias.name.split(".")[0] for alias in node.names)
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return frozenset({node.module.split(".")[0]})
    return frozenset()


def runtime_imports(node: ast.AST) -> frozenset[str]:
    if _guarded_by_type_checking(node):
        return frozenset()
    nested = (runtime_imports(child) for child in ast.iter_child_nodes(node))
    return _own_imports(node).union(*nested)


def _top_level_names(bundle: Path) -> frozenset[str]:
    return frozenset(entry.name.split(".")[0] for entry in bundle.iterdir())


def missing_imports(bundle: Path, packages: tuple[str, ...]) -> frozenset[str]:
    available = _top_level_names(bundle) | sys.stdlib_module_names
    sources = (source for package in packages for source in (bundle / package).rglob("*.py"))
    imported = frozenset().union(*(runtime_imports(ast.parse(source.read_text())) for source in sources))
    return frozenset(name for name in imported if name not in available)


def bundles_with(cloud_assembly: Path, package: str) -> tuple[Path, ...]:
    return tuple(sorted(path for path in cloud_assembly.glob(ASSET_PATTERN) if (path / package).is_dir()))


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail when a Lambda bundle imports a module it does not contain.")
    parser.add_argument("cloud_assembly", type=Path)
    parser.add_argument("packages", nargs="+")
    arguments = parser.parse_args()
    packages = tuple(arguments.packages)
    bundles = bundles_with(arguments.cloud_assembly, packages[0])
    missing = {str(bundle): sorted(missing_imports(bundle, packages)) for bundle in bundles}
    failures = {bundle: names for bundle, names in missing.items() if names}
    print("\n".join(f"{bundle}: missing {', '.join(names)}" for bundle, names in failures.items()))
    sys.exit(1 if failures or not bundles else 0)


if __name__ == "__main__":
    main()
