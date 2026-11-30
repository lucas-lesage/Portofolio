"""Jinja environment and rendering helpers."""
from __future__ import annotations

from pathlib import Path

import jinja2

from portfolio.config import SiteConfig
from portfolio.errors import ContentError
from portfolio.urls import asset_href, href


def make_environment(templates_dir: Path, config: SiteConfig) -> jinja2.Environment:
    """Jinja environment with the `href(route)` and `asset(rel)` globals."""
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(templates_dir)),
        undefined=jinja2.StrictUndefined,
        autoescape=jinja2.select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.globals["href"] = lambda route: href(config, route)
    env.globals["asset"] = lambda rel: asset_href(config, rel)
    return env


def render_template(env: jinja2.Environment, name: str, context: dict) -> str:
    """Render one template with its context."""
    try:
        return env.get_template(name).render(**context)
    except jinja2.UndefinedError as exc:
        raise ContentError(f"{name}: {exc.message}") from exc
