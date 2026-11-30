"""Loading and validation of content/site.yaml."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from portfolio.content import require_typography
from portfolio.errors import ContentError

_REQUIRED = (
    "site_url", "base_url", "languages", "default_language", "person", "cv",
    "pages", "nav", "ui", "repository_url", "copyright_year",
)


@dataclass(frozen=True)
class SiteConfig:
    site_url: str
    base_url: str
    languages: tuple[str, ...]
    default_language: str
    person: dict[str, str]
    cv: dict
    pages: dict[str, dict[str, str]]
    nav: tuple[str, ...]
    ui: dict[str, dict[str, str]]
    repository_url: str
    copyright_year: int


def normalise_base_url(raw: str) -> str:
    """Return raw with exactly one leading and one trailing slash."""
    stripped = raw.strip("/")
    return f"/{stripped}/" if stripped else "/"


def load_config(path: Path, base_url_override: str | None = None) -> SiteConfig:
    """Read and validate the site configuration at path."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ContentError(f"{path}: cannot read configuration ({exc})") from exc
    if not isinstance(data, dict):
        raise ContentError(f"{path}: top level must be a mapping")
    for key in _REQUIRED:
        if key not in data:
            raise ContentError(f"{path}: missing field '{key}'")

    languages = tuple(data["languages"])
    if data["default_language"] not in languages:
        raise ContentError(f"{path}: default_language must be one of languages")

    for page, segments in data["pages"].items():
        for lang in languages:
            if lang not in segments:
                raise ContentError(f"{path}: pages.{page} has no segment for '{lang}'")

    reference = set(data["ui"].get(languages[0], {}))
    for lang in languages:
        if lang not in data["ui"]:
            raise ContentError(f"{path}: ui has no entry for '{lang}'")
        diff = reference ^ set(data["ui"][lang])
        if diff:
            raise ContentError(
                f"{path}: ui keys differ between languages: {', '.join(sorted(diff))}"
            )

    for lang in languages:
        for key, text in data["ui"][lang].items():
            require_typography(f"{path.name}: field 'ui.{lang}.{key}'", str(text), lang)

    for lang in languages:
        if lang not in data["cv"].get("files", {}):
            raise ContentError(f"{path}: cv.files has no file for '{lang}'")

    raw_base = data["base_url"] if base_url_override is None else base_url_override
    return SiteConfig(
        site_url=data["site_url"].rstrip("/"),
        base_url=normalise_base_url(raw_base),
        languages=languages,
        default_language=data["default_language"],
        person=dict(data["person"]),
        cv={"enabled": bool(data["cv"]["enabled"]), "files": dict(data["cv"]["files"])},
        pages={k: dict(v) for k, v in data["pages"].items()},
        nav=tuple(data["nav"]),
        ui={k: dict(v) for k, v in data["ui"].items()},
        repository_url=data["repository_url"],
        copyright_year=int(data["copyright_year"]),
    )
