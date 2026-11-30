"""Load and validate the bilingual site content (projects and localized YAML)."""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import markdown
import yaml

from portfolio.errors import ContentError

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PROJECT_FILE_RE = re.compile(r"^(?P<slug>.+)\.(?P<lang>[a-z]{2})\.md$")
# Line placed in a project body to show the figures at that point (otherwise after the body).
FIGURES_MARKER = "<!-- figures -->"
REQUIRED_FIELDS = ("title", "summary", "year", "context", "order", "featured", "tags")


@dataclass(frozen=True)
class Link:
    label: str
    url: str


@dataclass(frozen=True)
class Figure:
    src: str  # relative to assets/
    alt: str
    caption: str
    rights: bool
    width: int = 0  # pixel size of the image, filled in at build time
    height: int = 0


@dataclass(frozen=True)
class Project:
    slug: str
    lang: str
    title: str
    summary: str
    year: str
    context: str
    order: int
    featured: bool
    tags: tuple[str, ...]
    links: tuple[Link, ...]
    figures: tuple[Figure, ...]
    body_html: str


def render_markdown(text: str) -> str:
    """Render Markdown to HTML (never `smarty`: it would create em dashes)."""
    return markdown.markdown(text, extensions=["extra", "sane_lists"])


def check_typography(text: str, lang: str) -> list[str]:
    """Return the typography problems of `text` for `lang` (empty when correct)."""
    problems = []
    if "\u2014" in text or "\u2013" in text:
        problems.append("em/en dash (U+2014/U+2013) is forbidden")
    if lang == "fr":
        if re.search(r"(?<![\w.])\d+\.\d+(?![\w.])", text):
            problems.append("decimal point between digits (use a comma in French)")
        if re.search(r"\d(?![\u00a0\u202f])\s*%", text):
            problems.append("'%' after a digit needs a no-break space (U+00A0)")
        if re.search(r" [;:!?](?!//)", text):
            problems.append("a normal space before ; : ! ? must be a no-break space (U+00A0)")
    elif lang == "en":
        if re.search(r"\b0,\d|\d,\d{1,2}\b", text):
            problems.append("decimal comma between digits (use a point in English)")
        if re.search(r"\d[ \u00a0\u202f]+%", text):
            problems.append("no space allowed between a digit and '%' in English")
    return problems


def require_typography(where: str, text: str, lang: str) -> None:
    problems = check_typography(text, lang)
    if problems:
        raise ContentError(f"{where} [{lang}]: {'; '.join(problems)}")


def _is_translated(value: Any, languages: tuple[str, ...]) -> bool:
    return isinstance(value, dict) and bool(value) and all(k in languages for k in value)


def _resolve(value: Any, lang: str, languages: tuple[str, ...], where: str, path: str) -> Any:
    """Resolve translated values for `lang` and check typography of every string."""
    if _is_translated(value, languages):
        missing = [code for code in languages if code not in value]
        if missing:
            raise ContentError(
                f"{where}: field '{path}' lacks translation(s): {', '.join(missing)}"
            )
        return _resolve(value[lang], lang, languages, where, path)
    if isinstance(value, dict):
        return {k: _resolve(v, lang, languages, where, f"{path}.{k}" if path else str(k))
                for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, lang, languages, where, f"{path}[{i}]") for i, v in enumerate(value)]
    if isinstance(value, str):
        require_typography(f"{where}: field '{path}'", value, lang)
    return value


def load_localized_yaml(path: Path, languages: tuple[str, ...]) -> dict[str, Any]:
    """Load a YAML file and return `{lang: structure with translations resolved}`."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ContentError(f"{path.name}: cannot read YAML ({exc})") from exc
    return {lang: _resolve(raw, lang, languages, path.name, "") for lang in languages}


def _split_front_matter(path: Path) -> tuple[dict[str, Any], str]:
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) < 3 or parts[0].strip():
        raise ContentError(f"{path.name}: missing YAML front matter between two '---' lines")
    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        raise ContentError(f"{path.name}: invalid front matter ({exc})") from exc
    if not isinstance(meta, dict):
        raise ContentError(f"{path.name}: front matter must be a mapping")
    return meta, parts[2]


def _build_project(path: Path, slug: str, lang: str) -> Project:
    name = path.name
    meta, body = _split_front_matter(path)
    for field in REQUIRED_FIELDS:
        if field not in meta:
            raise ContentError(f"{name}: missing required field '{field}'")
    try:
        links = tuple(
            Link(str(item["label"]), str(item["url"])) for item in meta.get("links") or []
        )
        figures = tuple(
            Figure(str(f["src"]), str(f["alt"]), str(f["caption"]), bool(f["rights"]))
            for f in meta.get("figures") or []
        )
    except (KeyError, TypeError) as exc:
        raise ContentError(f"{name}: invalid links/figures entry (missing {exc})") from exc
    for field in ("title", "summary", "context"):
        require_typography(f"{name}: field '{field}'", str(meta[field]), lang)
    for tag in meta["tags"]:
        require_typography(f"{name}: field 'tags'", str(tag), lang)
    for link in links:
        require_typography(f"{name}: link label", link.label, lang)
    for fig in figures:
        require_typography(f"{name}: figure alt", fig.alt, lang)
        require_typography(f"{name}: figure caption", fig.caption, lang)
    require_typography(f"{name}: body", body, lang)
    return Project(
        slug=slug, lang=lang, title=str(meta["title"]), summary=str(meta["summary"]),
        year=str(meta["year"]), context=str(meta["context"]), order=int(meta["order"]),
        featured=bool(meta["featured"]), tags=tuple(str(t) for t in meta["tags"]),
        links=links, figures=figures, body_html=render_markdown(body),
    )


def _check_consistency(slug: str, by_lang: dict[str, Project], languages: tuple[str, ...]) -> None:
    ref = by_lang[languages[0]]
    checks = {
        "order": lambda p: p.order,
        "featured": lambda p: p.featured,
        "year": lambda p: p.year,
        "figures (src)": lambda p: [f.src for f in p.figures],
        "links (url)": lambda p: [link.url for link in p.links],
    }
    for lang in languages[1:]:
        for field, get in checks.items():
            if get(by_lang[lang]) != get(ref):
                raise ContentError(
                    f"project '{slug}': field '{field}' differs between "
                    f"{languages[0]} and {lang}"
                )


def load_projects(projects_dir: Path, languages: tuple[str, ...]) -> dict[str, list[Project]]:
    """Load `<slug>.<lang>.md` files; return projects per language sorted by `order`."""
    found: dict[str, dict[str, Path]] = {}
    for path in sorted(projects_dir.glob("*.md")):
        match = PROJECT_FILE_RE.match(path.name)
        if not match or match["lang"] not in languages or not SLUG_RE.match(match["slug"]):
            raise ContentError(
                f"{path.name}: expected '<slug>.<lang>.md' with slug [a-z0-9-] "
                f"and lang in {languages}"
            )
        found.setdefault(match["slug"], {})[match["lang"]] = path
    result: dict[str, list[Project]] = {lang: [] for lang in languages}
    for slug, files in found.items():
        for lang in languages:
            if lang not in files:
                raise ContentError(f"{slug}.{lang}.md: missing translation of project '{slug}'")
        by_lang = {lang: _build_project(files[lang], slug, lang) for lang in languages}
        _check_consistency(slug, by_lang, languages)
        for lang in languages:
            result[lang].append(by_lang[lang])
    for projects in result.values():
        projects.sort(key=lambda p: p.order)
    return result
