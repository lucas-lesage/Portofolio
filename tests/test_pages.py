"""Tests for navigation, accessibility, SEO and layout details of the built site."""
import re

import pytest

from portfolio.build import build_site
from tests.conftest import ROOT, fixture_paths


def read(site, name):
    return (site / name).read_text(encoding="utf-8")


def test_nav_wraps_on_small_screens_and_does_not_scroll():
    css = (ROOT / "static/css/layout.css").read_text(encoding="utf-8")
    assert "flex-wrap: wrap" in css.split(".site-header nav a")[0]
    assert "overflow-x" not in css and "scrollbar" not in css


def test_timeline_uses_list_role_and_plain_spans(built_real_site):
    html = read(built_real_site, "fr/parcours/index.html")
    assert '<ol class="timeline" role="list">' in html
    assert "<time" not in html and 'class="timeline-period"' in html


def test_404_has_a_single_h1_with_both_languages(built_real_site):
    html = read(built_real_site, "404.html")
    assert html.count("<h1") == 1
    h1 = re.search(r"<h1>(.*?)</h1>", html, re.S).group(1)
    assert 'lang="en"' in h1 and "Page introuvable" in h1 and "Page not found" in h1


def test_root_and_404_footers_are_bilingual(built_real_site):
    for name in ("index.html", "404.html"):
        html = read(built_real_site, name)
        assert "Textes et images" in html and "Texts and images" in html
        assert "Code source du site" in html and "Site source code" in html
        assert html.count('class="button button-secondary"') == 2


def test_footer_names_the_city(built_real_site):
    for name in ("fr/index.html", "en/index.html"):
        assert "Lucas Lesage, Dijon" in read(built_real_site, name)


def test_figures_have_pixel_dimensions(built_real_site):
    html = read(built_real_site, "fr/projets/lincoln-proteases/index.html")
    images = re.findall(r"<img [^>]*>", html)
    assert len(images) == 3
    for tag in images:
        assert re.search(r'width="[1-9]\d*"', tag) and re.search(r'height="[1-9]\d*"', tag)


def test_missing_figure_image_fails_the_build(tmp_path):
    from portfolio.errors import ContentError
    from tests.conftest import fixture_paths_without
    paths = fixture_paths_without(tmp_path / "src", [])
    paths = type(paths)(paths.content, paths.templates, tmp_path / "empty-static")
    (tmp_path / "empty-static").mkdir()
    with pytest.raises(ContentError, match="missing image"):
        build_site(paths, tmp_path / "out")


@pytest.mark.parametrize("lang, needle", [
    ("fr", "à la recherche d&#39;un stage de fin d&#39;études en R&amp;D à partir du 15 mars 2027"),
    ("en", "looking for a final-year R&amp;D internship starting on 15 March 2027"),
])
def test_home_description_says_who_and_what(built_real_site, lang, needle):
    html = read(built_real_site, f"{lang}/index.html")
    description = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
    assert needle in description
    assert "ingénieur" in html.split("</title>")[0] or "engineering" in html.split("</title>")[0]


def test_open_graph_and_favicon(built_real_site):
    html = read(built_real_site, "fr/index.html")
    for prop in ("og:title", "og:description", "og:url", "og:type", "og:locale",
                 "og:locale:alternate"):
        assert f'property="{prop}"' in html
    assert 'content="fr_FR"' in html and 'content="en_US"' in html
    assert 'content="website"' in html
    assert 'rel="icon" type="image/svg+xml"' in html
    assert (built_real_site / "assets/img/favicon.svg").is_file()
    assert "og:url" not in read(built_real_site, "404.html")


def test_fixture_pages_carry_open_graph(tmp_path):
    build_site(fixture_paths(), tmp_path)
    assert 'property="og:url"' in (tmp_path / "fr/projets/alpha/index.html").read_text()
