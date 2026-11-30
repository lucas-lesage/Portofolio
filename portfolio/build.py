"""Build the static site: load content, render every page, copy assets."""
from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from portfolio.config import SiteConfig, load_config
from portfolio.content import FIGURES_MARKER, Project, load_localized_yaml, load_projects
from portfolio.errors import ContentError
from portfolio.render import make_environment, render_template
from portfolio.urls import absolute_url, href, page_route, project_route, route_to_file

PAGES = (
    ("home", "home.html", "home_title", "home_description"),
    ("projects", "projects.html", "projects_title", "projects_description"),
    ("skills", "skills.html", "skills_title", "skills_description"),
    ("background", "background.html", "background_title", "background_description"),
)


@dataclass(frozen=True)
class SitePaths:
    content: Path
    templates: Path
    static: Path

    @classmethod
    def from_root(cls, root: Path) -> "SitePaths":
        root = Path(root)
        return cls(root / "content", root / "templates", root / "static")


@dataclass
class BuildResult:
    routes: list[str] = field(default_factory=list)


def _load_mapping(path: Path, languages: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Localized YAML whose absence or empty root means 'no content'."""
    if not path.exists():
        return {lang: {} for lang in languages}
    data = load_localized_yaml(path, languages)
    for lang, root in data.items():
        if root is None:
            data[lang] = {}
        elif not isinstance(root, dict):
            raise ContentError(f"{path.name}: top level must be a mapping")
    return data


HOME_DEFAULTS = {"title_line": "", "pitch": "", "seeking": "", "contact_intro": "", "highlights": []}


def _normalise_home(home: dict) -> dict:
    return {**HOME_DEFAULTS, **{k: v for k, v in home.items() if v is not None}}


def _normalise_timeline(entries: list) -> list:
    return [{"description": "", **entry} for entry in entries]


def _ensure_outside_sources(paths: SitePaths, out_dir: Path) -> None:
    out = out_dir.resolve()
    for source in (paths.content, paths.templates, paths.static):
        resolved = source.resolve()
        if resolved == out or out in resolved.parents:
            raise ContentError(f"refusing to empty '{out_dir}': it contains the sources '{source}'")


def _empty(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for child in out_dir.iterdir():
        shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()


def _write(out_file: Path, html: str) -> None:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(html, encoding="utf-8")


def _featured(home: dict, projects: list[Project]) -> list[Project]:
    by_slug = {p.slug: p for p in projects}
    result = []
    for slug in home.get("featured") or []:
        if slug not in by_slug:
            raise ContentError(f"home.yaml: featured project '{slug}' does not exist")
        result.append(by_slug[slug])
    return result


def _skills(groups: list, projects: list[Project], config: SiteConfig, lang: str) -> list:
    """Skill groups with each item's `projects` slugs resolved to links."""
    by_slug = {p.slug: p for p in projects}
    for group in groups:
        group.setdefault("families", [])
        for family in group["families"]:
            family.setdefault("items", [])
            for item in family["items"]:
                item.setdefault("context", "")
                links = []
                for slug in item.get("projects") or []:
                    if slug not in by_slug:
                        raise ContentError(f"skills.yaml: project '{slug}' does not exist")
                    links.append({"title": by_slug[slug].title,
                                  "href": href(config, project_route(config, slug, lang))})
                item["project_links"] = links
    return groups


def _common(config: SiteConfig, lang: str, page_key: str, route: str,
           twin_route: str, alternates: dict[str, str]) -> dict:
    other = next(code for code in config.languages if code != lang)
    nav = []
    for key in config.nav:
        target = page_route(config, "home" if key == "contact" else key, lang)
        nav.append({
            "key": key,
            "label": config.ui[lang][f"nav_{key}"],
            "href": href(config, target) + ("#contact" if key == "contact" else ""),
            "current": key == page_key or (key == "projects" and page_key == "project"),
        })
    cv = config.cv
    cv_href = f"{config.base_url}assets/{cv['files'][lang]}" if cv["enabled"] else None
    return {
        "lang": lang, "other_lang": other, "ui": config.ui[lang], "person": config.person,
        "config": config, "page_key": page_key, "route": route, "alternates": alternates,
        "canonical": absolute_url(config, route), "default_url": absolute_url(config, ""),
        "switch_href": href(config, twin_route), "nav": nav, "cv_href": cv_href,
        "noindex": False,
        "home_href": href(config, page_route(config, "home", lang)),
        "projects_href": href(config, page_route(config, "projects", lang)),
    }


def build_site(paths: SitePaths, out_dir: Path, base_url: str | None = None) -> BuildResult:
    """Write the whole bilingual site to out_dir (emptied first)."""
    out_dir = Path(out_dir)
    _ensure_outside_sources(paths, out_dir)
    config = load_config(paths.content / "site.yaml", base_url)
    langs = config.languages
    has_projects = (paths.content / "projects").is_dir()
    projects = (load_projects(paths.content / "projects", langs) if has_projects
                else {lang: [] for lang in langs})
    home = _load_mapping(paths.content / "home.yaml", langs)
    skills = _load_mapping(paths.content / "skills.yaml", langs)
    timeline = _load_mapping(paths.content / "timeline.yaml", langs)
    env = make_environment(paths.templates, config)

    _empty(out_dir)
    shutil.copytree(paths.static, out_dir / "assets")
    result = BuildResult()

    def emit(template: str, route: str, context: dict) -> None:
        _write(route_to_file(out_dir, route), render_template(env, template, context))
        result.routes.append(route)

    for lang in langs:
        other = next(code for code in langs if code != lang)
        ui = config.ui[lang]
        project_href = lambda slug, lang=lang: href(config, project_route(config, slug, lang))
        for key, template, title_key, desc_key in PAGES:
            route = page_route(config, key, lang)
            alternates = {code: absolute_url(config, page_route(config, key, code)) for code in langs}
            context = _common(config, lang, key, route, page_route(config, key, other), alternates)
            context.update(title=ui[title_key], description=ui[desc_key], project_href=project_href)
            if key == "home":
                context.update(home=_normalise_home(home[lang]), featured=_featured(home[lang], projects[lang]) if has_projects else [])
            elif key == "projects":
                context.update(projects=projects[lang])
            elif key == "skills":
                context.update(skills=_skills(skills[lang].get("groups") or [], projects[lang], config, lang))
            else:
                context.update(timeline=_normalise_timeline(timeline[lang].get("entries") or []))
            emit(template, route, context)
        for project in projects[lang]:
            route = project_route(config, project.slug, lang)
            alternates = {code: absolute_url(config, project_route(config, project.slug, code))
                          for code in langs}
            context = _common(config, lang, "project", route,
                              project_route(config, project.slug, other), alternates)
            before, found, after = project.body_html.partition(FIGURES_MARKER)
            context.update(title=f"{project.title} | {ui['site_title']}", description=project.summary,
                           project=project, project_href=project_href,
                           body_before=before, body_after=after, figures_inline=bool(found))
            emit("project.html", route, context)

    bilingual = _common(config, config.default_language, "root", "", "", {})
    bilingual.update(title=config.ui[config.default_language]["root_title"],
                     description=config.ui[config.default_language]["root_description"])
    _write(out_dir / "index.html", render_template(env, "root.html", bilingual))
    not_found = dict(bilingual, page_key="404", canonical=None, noindex=True,
                     title=config.ui[config.default_language]["not_found_title"])
    _write(out_dir / "404.html", render_template(env, "404.html", not_found))
    return result
