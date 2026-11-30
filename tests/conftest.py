"""Shared test helpers."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def write_config(tmp_path: Path, **overrides) -> Path:
    """Write a copy of the real site.yaml with top-level keys overridden."""
    data = yaml.safe_load((ROOT / "content/site.yaml").read_text(encoding="utf-8"))
    data.update(overrides)
    path = tmp_path / "site.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return path
