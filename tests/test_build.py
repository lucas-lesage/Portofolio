"""Tests for the site generator and the site checker."""
import re
import shutil
import subprocess
import sys

import pytest

from portfolio.build import SitePaths, build_site
from portfolio.errors import ContentError
from tests.conftest import (
    FIXTURE,
    ROOT,
    fixture_paths,
    fixture_paths_with_featured,
    fixture_paths_without,
    write,
)
from tests.sitecheck import check_site

ROUTES = ["fr/", "en/", "fr/projets/", "en/projects/", "fr/projets/alpha/", "en/projects/beta/",
          "fr/competences/", "en/skills/", "fr/parcours/", "en/background/"]


def test_fixture_site_builds(tmp_path):
    result = build_site(fixture_paths(), tmp_path)
    for route in ROUTES:
        assert route in result.routes and (tmp_path / route / "index.html").exists()
    assert (tmp_path / "index.html").exists() and (tmp_path / "404.html").exists()
    assert (tmp_path / "assets/js/lang.js").exists()


@pytest.mark.parametrize("base", ["/", "/Portofolio/"])
def test_fixture_site_is_consistent(tmp_path, base):
    build_site(fixture_paths(), tmp_path, base_url=base)
    assert check_site(tmp_path, base) == []


def test_switch_points_to_twin_page(tmp_path):
    build_site(fixture_paths(), tmp_path)
    html = (tmp_path / "fr/projets/alpha/index.html").read_text()
    assert 'href="/en/projects/alpha/"' in html and "data-lang-switch" in html


def test_root_page_has_fallback_links(tmp_path):
    build_site(fixture_paths(), tmp_path)
    html = (tmp_path / "index.html").read_text()
    assert 'href="/fr/"' in html and 'href="/en/"' in html


def test_cv_button_hidden_when_disabled(tmp_path):
    build_site(fixture_paths(), tmp_path)
    assert "files/cv-" not in (tmp_path / "fr/index.html").read_text()


def test_build_refuses_to_wipe_sources(tmp_path):
    with pytest.raises(ContentError):
        build_site(fixture_paths(), FIXTURE)
    assert (FIXTURE / "content/site.yaml").exists()


def test_missing_optional_content_builds(tmp_path):
    paths = fixture_paths_without(tmp_path, ["skills.yaml", "timeline.yaml", "projects"])
    build_site(paths, tmp_path / "out")
    assert (tmp_path / "out/fr/competences/index.html").exists()
    assert check_site(tmp_path / "out", "/") == []


def test_unknown_featured_slug_is_reported(tmp_path):
    with pytest.raises(ContentError, match="featured.*gamma"):
        build_site(fixture_paths_with_featured(tmp_path, ["alpha", "gamma"]), tmp_path / "out")


@pytest.mark.parametrize("text", ["- a\n- b\n", "just text\n"])
def test_non_mapping_yaml_root_is_reported(tmp_path, text):
    paths = fixture_paths_without(tmp_path, [])
    write(paths.content / "skills.yaml", text)
    with pytest.raises(ContentError, match="skills.yaml"):
        build_site(paths, tmp_path / "out")


def test_empty_yaml_file_is_treated_as_empty(tmp_path):
    paths = fixture_paths_without(tmp_path, [])
    write(paths.content / "timeline.yaml", "")
    build_site(paths, tmp_path / "out")
    assert (tmp_path / "out/en/background/index.html").exists()


def test_pages_declare_language_and_alternates(tmp_path):
    build_site(fixture_paths(), tmp_path)
    html = (tmp_path / "en/skills/index.html").read_text()
    assert '<html lang="en"' in html and 'data-page="skills"' in html
    assert 'rel="canonical" href="https://lucas-lesage.github.io/en/skills/"' in html
    assert 'hreflang="fr" href="https://lucas-lesage.github.io/fr/competences/"' in html
    assert 'hreflang="x-default" href="https://lucas-lesage.github.io/"' in html
    assert 'id="contact"' in (tmp_path / "fr/index.html").read_text()
    assert 'href="/en/#contact"' in html


def test_featured_follow_home_order_and_figure_rights(tmp_path):
    build_site(fixture_paths(), tmp_path)
    home = (tmp_path / "fr/index.html").read_text()
    assert "Projet Alpha" in home and "Beta" not in home
    page = (tmp_path / "fr/projets/alpha/index.html").read_text()
    assert "Reproduction interdite sans autorisation." in page
    assert "<figcaption>" in page and "/assets/img/test/alpha.png" in page


def test_no_forbidden_dashes_in_output(tmp_path):
    build_site(fixture_paths(), tmp_path)
    for path in tmp_path.rglob("*.html"):
        assert "\u2014" not in path.read_text() and "\u2013" not in path.read_text()


def test_lang_js_contract():
    js = (ROOT / "static/js/lang.js").read_text()
    assert "location.replace(" in js and "dataset.baseUrl" in js
    assert js.count("try") >= 2 and "localStorage" in js


def test_templates_have_no_hard_coded_words():
    for path in (ROOT / "templates").rglob("*.html"):
        text = re.sub(r"\{[{%#].*?[}%#]\}", "", path.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r"<[^>]*>", "", text)
        assert not re.search(r"[A-Za-zÀ-ÿ]{3,}", text), path.name


def test_sitecheck_detects_problems(tmp_path):
    build_site(fixture_paths(), tmp_path)
    page = tmp_path / "fr/projets/index.html"
    html = page.read_text()
    page.write_text(html.replace('<html lang="fr"', '<html lang="en"', 1).replace(
        "</main>", '<a href="/nope/">x</a><img src="/assets/missing.png" alt="">{{ x }}</main>', 1))
    problems = " ".join(check_site(tmp_path, "/"))
    assert "does not match folder" in problems and "/nope/" in problems
    assert "missing.png" in problems and "unrendered" in problems


def test_cli_builds_real_repository(tmp_path):
    out = tmp_path / "site"
    run = subprocess.run([sys.executable, "build.py", "--out", str(out)], cwd=ROOT,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert check_site(out, "/") == []


def test_cli_reports_content_error(tmp_path):
    repo = tmp_path / "repo"  # a throwaway copy: the real repository must never be a target
    repo.mkdir()
    for name in ("build.py", "portfolio", "content", "templates", "static"):
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(source, repo / name)
    run = subprocess.run([sys.executable, "build.py", "--out", str(repo / "content")], cwd=repo,
                         capture_output=True, text=True)
    assert run.returncode == 1 and run.stderr.strip()
    assert (repo / "content/site.yaml").exists()


def test_site_paths_from_root():
    paths = SitePaths.from_root(ROOT)
    assert paths.content == ROOT / "content" and paths.static == ROOT / "static"


def test_undefined_template_variable_fails(tmp_path):
    from portfolio.config import load_config
    from portfolio.render import make_environment, render_template
    templates = tmp_path / "t"
    write(templates / "x.html", "{{ missing }}")
    env = make_environment(templates, load_config(FIXTURE / "content/site.yaml"))
    with pytest.raises(ContentError, match='missing'):
        render_template(env, "x.html", {})


def test_unknown_timeline_kind_fails_build(tmp_path):
    paths = fixture_paths_without(tmp_path, [])
    write(paths.content / "timeline.yaml",
          "entries:\n  - {period: '2020', title: T, place: P, kind: bogus}\n")
    with pytest.raises(ContentError, match="kind_bogus"):
        build_site(paths, tmp_path / "out")
