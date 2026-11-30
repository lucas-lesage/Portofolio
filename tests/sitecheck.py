"""Reusable consistency checker for a built site."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

EXEMPT_PAGES = ("index.html", "404.html")  # bilingual pages at the site root


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang: str | None = None
        self.refs: list[tuple[str, str]] = []  # (tag, url)
        self.ids: set[str] = set()
        self.switches: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if a.get("id"):
            self.ids.add(a["id"])
        if "data-lang-switch" in a and a.get("href"):
            self.switches.append(a["href"])
        for attr in ("href", "src"):
            if a.get(attr) and not (tag == "link" and a.get("rel") in ("canonical", "alternate")):
                self.refs.append((tag, a[attr]))


def _parse(path: Path) -> _Page:
    page = _Page()
    page.feed(path.read_text(encoding="utf-8"))
    return page


def _target(out_dir: Path, base_url: str, url: str) -> Path | None:
    """Output file a root-relative URL points to, or None when outside base_url."""
    path = urlsplit(url).path
    if not path.startswith(base_url):
        return None
    rel = path[len(base_url):]
    return out_dir / rel / "index.html" if rel == "" or rel.endswith("/") else out_dir / rel


def check_site(out_dir: Path, base_url: str) -> list[str]:
    """Return the problems found in the built site (empty when consistent)."""
    out_dir = Path(out_dir)
    problems: list[str] = []
    pages = {p: _parse(p) for p in sorted(out_dir.rglob("*.html"))}
    for path, page in pages.items():
        name = path.relative_to(out_dir).as_posix()
        text = path.read_text(encoding="utf-8")
        if "{{" in text or "{%" in text:
            problems.append(f"{name}: unrendered template syntax")
        folder = name.split("/")[0]
        if name not in EXEMPT_PAGES:
            if page.lang != folder:
                problems.append(f"{name}: <html lang={page.lang!r}> does not match folder '{folder}'")
            if len(page.switches) != 1:
                problems.append(f"{name}: expected one language switch link, found {len(page.switches)}")
            for sw in page.switches:
                target = _target(out_dir, base_url, sw)
                other = target.relative_to(out_dir).parts[0] if target else None
                if target is None or not target.exists() or other == folder:
                    problems.append(f"{name}: broken language switch '{sw}'")
        for tag, url in page.refs:
            parts = urlsplit(url)
            if parts.scheme or url.startswith("//"):
                continue  # external, mailto:, tel:
            if not parts.path:  # same-page fragment
                if parts.fragment and parts.fragment not in page.ids:
                    problems.append(f"{name}: missing anchor '#{parts.fragment}'")
                continue
            target = _target(out_dir, base_url, url)
            if target is None or not target.is_file():
                problems.append(f"{name}: broken <{tag}> '{url}'")
            elif parts.fragment and target.suffix == ".html":
                ids = pages[target].ids if target in pages else _parse(target).ids
                if parts.fragment not in ids:
                    problems.append(f"{name}: missing anchor in '{url}'")
    return problems
