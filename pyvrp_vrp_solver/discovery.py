from __future__ import annotations

from pathlib import Path
from typing import Iterable


DEFAULT_EXTENSIONS = frozenset({"vrp", "txt"})


def normalise_extensions(extensions: str | Iterable[str] | None = None) -> set[str]:
    if extensions is None:
        return set(DEFAULT_EXTENSIONS)

    if isinstance(extensions, str):
        raw_extensions = extensions.split(",")
    else:
        raw_extensions = extensions

    return {ext.strip().lower().lstrip(".") for ext in raw_extensions if ext and ext.strip()}


def iter_instance_paths(
    data_dir: str | Path,
    pattern: str = "*.*",
    extensions: str | Iterable[str] | None = None,
) -> list[Path]:
    base = Path(data_dir)
    exts = normalise_extensions(extensions)
    return sorted(
        path
        for path in base.glob(pattern)
        if path.is_file() and path.suffix.lower().lstrip(".") in exts
    )


def list_instance_paths(data_dir: str | Path) -> list[Path]:
    return iter_instance_paths(data_dir, "*.*", DEFAULT_EXTENSIONS)


def resolve_instance_path(instance: str, data_dir: str | Path) -> Path:
    raw_path = Path(instance).expanduser()
    candidate = raw_path if raw_path.is_absolute() or raw_path.parent != Path(".") else Path(data_dir) / raw_path

    if candidate.is_file():
        return candidate

    if candidate.suffix:
        raise FileNotFoundError(f"Instance file not found: {candidate}")

    directory = candidate.parent
    if not directory.is_dir():
        raise FileNotFoundError(f"Instance directory not found: {directory}")

    allowed_extensions = {ext.lower().lstrip(".") for ext in DEFAULT_EXTENSIONS}
    matches = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.stem.lower() == candidate.name.lower()
        and path.suffix.lower().lstrip(".") in allowed_extensions
    )

    if not matches:
        exts = ", ".join(f".{ext}" for ext in sorted(allowed_extensions))
        raise FileNotFoundError(f"Instance file not found: {candidate} (tried extensions: {exts})")

    if len(matches) > 1:
        choices = ", ".join(str(path) for path in matches)
        raise ValueError(f"Ambiguous instance name {instance!r}. Matches: {choices}")

    return matches[0]
