"""Shared test helpers."""
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests/fixtures/site"


def write_config(tmp_path: Path, **overrides) -> Path:
    """Write a copy of the real site.yaml with top-level keys overridden."""
    data = yaml.safe_load((ROOT / "content/site.yaml").read_text(encoding="utf-8"))
    data.update(overrides)
    path = tmp_path / "site.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return path


def write(path: Path, text: str) -> Path:
    """Write text to path (UTF-8) and return the path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def copy_projects_without(tmp_path: Path, filename: str) -> Path:
    """Copy the fixture projects to tmp_path, leaving one file out."""
    dest = tmp_path / "projects"
    shutil.copytree(FIXTURE / "content/projects", dest)
    (dest / filename).unlink()
    return dest


def copy_projects_with(tmp_path: Path, filename: str, body: str | None = None, **front) -> Path:
    """Copy the fixture projects, overriding front matter keys and/or the body of one file."""
    dest = tmp_path / "projects"
    shutil.copytree(FIXTURE / "content/projects", dest)
    target = dest / filename
    _, raw, old_body = target.read_text(encoding="utf-8").split("---\n", 2)
    meta = yaml.safe_load(raw)
    meta.update(front)
    new_body = old_body if body is None else "\n" + body + "\n"
    target.write_text(
        "---\n" + yaml.safe_dump(meta, allow_unicode=True) + "---\n" + new_body, encoding="utf-8"
    )
    return dest
