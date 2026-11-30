"""Route helpers. A route is a site-relative path such as 'fr/projets/'."""
from __future__ import annotations

from pathlib import Path

from portfolio.config import SiteConfig


def page_route(config: SiteConfig, page: str, lang: str) -> str:
    """Route of a top-level page in a language ('fr/' for the home page)."""
    segment = config.pages[page][lang]
    return f"{lang}/{segment}/" if segment else f"{lang}/"


def project_route(config: SiteConfig, slug: str, lang: str) -> str:
    """Route of a project detail page."""
    return f"{page_route(config, 'projects', lang)}{slug}/"


def href(config: SiteConfig, route: str) -> str:
    """Root-relative link to a route, honouring base_url."""
    return f"{config.base_url}{route}"


def asset_href(config: SiteConfig, rel: str) -> str:
    """Link to a file under assets/."""
    return f"{config.base_url}assets/{rel}"


def absolute_url(config: SiteConfig, route: str) -> str:
    """Fully qualified URL of a route."""
    return f"{config.site_url}{href(config, route)}"


def route_to_file(out_dir: Path, route: str) -> Path:
    """Output file for a route."""
    return Path(out_dir) / route / "index.html"
