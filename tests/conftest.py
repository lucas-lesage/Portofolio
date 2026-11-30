"""Shared test helpers."""
import atexit
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

import yaml

from portfolio.build import SitePaths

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


_MERGED_STATIC: Path | None = None


def _fixture_static() -> Path:
    """Real static files plus the fixture-only files, merged once per test run."""
    global _MERGED_STATIC
    if _MERGED_STATIC is None:
        merged = Path(tempfile.mkdtemp(prefix="fixture-static-"))
        atexit.register(shutil.rmtree, merged, ignore_errors=True)
        shutil.copytree(ROOT / "static", merged, dirs_exist_ok=True)
        shutil.copytree(FIXTURE / "static", merged, dirs_exist_ok=True)
        _MERGED_STATIC = merged
    return _MERGED_STATIC


def fixture_paths() -> SitePaths:
    """Fixture content with the real templates and the real static files."""
    return SitePaths(
        content=FIXTURE / "content", templates=ROOT / "templates", static=_fixture_static()
    )


def fixture_paths_without(tmp_path: Path, names: list[str]) -> SitePaths:
    """Fixture paths whose content is a copy in tmp_path lacking some files or folders."""
    content = tmp_path / "content"
    shutil.copytree(FIXTURE / "content", content)
    for name in names:
        target = content / name
        shutil.rmtree(target) if target.is_dir() else target.unlink()
    return replace(fixture_paths(), content=content)


def fixture_paths_with_featured(tmp_path: Path, slugs: list[str]) -> SitePaths:
    """Fixture paths whose home.yaml lists `slugs` as featured projects."""
    paths = fixture_paths_without(tmp_path, [])
    home = paths.content / "home.yaml"
    data = yaml.safe_load(home.read_text(encoding="utf-8"))
    data["featured"] = slugs
    home.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return paths


import pytest  # noqa: E402

from portfolio.build import build_site  # noqa: E402


@pytest.fixture(scope="session")
def built_real_site(tmp_path_factory) -> Path:
    """The real repository built once into a temporary folder."""
    out = tmp_path_factory.mktemp("real-site")
    build_site(SitePaths.from_root(ROOT), out)
    return out


def iter_strings(value):
    """Yield every string found in a nested structure of dicts and lists."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from iter_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from iter_strings(item)


def make_white_png(path: Path, size: tuple[int, int]) -> Path:
    """Write a plain white PNG of the given size and return its path."""
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, "white").save(path)
    return path


def all_project_text(projects_dir: Path) -> str:
    """Concatenated text of every project file (front matter and body)."""
    return "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(projects_dir.glob("*.md"))
    )
