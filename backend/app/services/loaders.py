"""Readers for the upstream source files."""

import json
from pathlib import Path
from typing import Any


class SourceLoadError(RuntimeError):
    """Raised when a source file cannot be read or parsed."""


def load_records(path: Path) -> list[Any]:
    """Load a JSON array of records from disk."""
    try:
        with path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError as exc:
        raise SourceLoadError(f"Source file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SourceLoadError(f"Invalid JSON in {path}: {exc}") from exc
    except OSError as exc:
        raise SourceLoadError(f"Cannot read {path}: {exc}") from exc

    if not isinstance(payload, list):
        raise SourceLoadError(
            f"Expected a JSON array in {path}, got {type(payload).__name__}"
        )
    return payload
