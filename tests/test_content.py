"""Tests for content loading and typography checks."""
import pytest

from portfolio.content import (
    check_typography,
    load_localized_yaml,
    load_projects,
    render_markdown,
)
from portfolio.errors import ContentError
from tests.conftest import FIXTURE, copy_projects_with, copy_projects_without, write

LANGS = ("fr", "en")
NB = "\u00a0"


def test_localized_yaml_resolves_each_language(tmp_path):
    p = write(tmp_path / "x.yaml", "title: {fr: Bonjour, en: Hello}\nyear: 2026\n")
    data = load_localized_yaml(p, LANGS)
    assert data["fr"] == {"title": "Bonjour", "year": 2026}
    assert data["en"]["title"] == "Hello"


def test_localized_yaml_resolves_nested_lists(tmp_path):
    p = write(tmp_path / "x.yaml", "items:\n  - name: Plain\n    ctx: {fr: A, en: B}\n")
    data = load_localized_yaml(p, LANGS)
    assert data["en"]["items"] == [{"name": "Plain", "ctx": "B"}]


def test_partial_translation_is_reported(tmp_path):
    p = write(tmp_path / "x.yaml", "title: {fr: Bonjour}\n")
    with pytest.raises(ContentError, match="x.yaml.*title.*en"):
        load_localized_yaml(p, LANGS)


def test_yaml_typography_is_checked_per_language(tmp_path):
    p = write(tmp_path / "x.yaml", "title: {fr: Bonjour, en: \"Hello \\u2014 you\"}\n")
    with pytest.raises(ContentError, match="x.yaml.*title"):
        load_localized_yaml(p, LANGS)


def test_yaml_shared_string_is_checked_against_each_language(tmp_path):
    p = write(tmp_path / "x.yaml", "note: 12.5 g\n")
    with pytest.raises(ContentError, match="x.yaml.*note"):
        load_localized_yaml(p, LANGS)


def test_fixture_yaml_files_load():
    for name in ("home", "skills", "timeline"):
        data = load_localized_yaml(FIXTURE / f"content/{name}.yaml", LANGS)
        assert set(data) == set(LANGS)


def test_projects_load_sorted():
    projects = load_projects(FIXTURE / "content/projects", LANGS)
    assert [p.slug for p in projects["fr"]] == ["alpha", "beta"]
    assert "<h2" in projects["en"][0].body_html
    alpha = projects["en"][0]
    assert alpha.featured and alpha.order == 1
    assert alpha.figures[0].rights and alpha.figures[0].src == "img/test/alpha.png"
    assert alpha.links[0].url == "https://example.org/alpha"
    assert projects["en"][1].figures == ()


def test_missing_translation_is_reported(tmp_path):
    with pytest.raises(ContentError, match="alpha.en.md"):
        load_projects(copy_projects_without(tmp_path, "alpha.en.md"), LANGS)


def test_language_independent_fields_must_match(tmp_path):
    with pytest.raises(ContentError, match="alpha.*order"):
        load_projects(copy_projects_with(tmp_path, "alpha.en.md", order=9), LANGS)


def test_missing_required_field_is_reported(tmp_path):
    dest = copy_projects_with(tmp_path, "beta.fr.md")
    path = dest / "beta.fr.md"
    path.write_text(path.read_text(encoding="utf-8").replace("summary:", "resume:"), encoding="utf-8")
    with pytest.raises(ContentError, match="beta.fr.md.*summary"):
        load_projects(dest, LANGS)


def test_bad_slug_is_reported(tmp_path):
    dest = copy_projects_with(tmp_path, "beta.fr.md")
    (dest / "beta.fr.md").rename(dest / "Bad_Slug.fr.md")
    with pytest.raises(ContentError, match="Bad_Slug"):
        load_projects(dest, LANGS)


@pytest.mark.parametrize("text, lang, ok", [
    (f"près de 90{NB}%", "fr", True), ("près de 90 %", "fr", False), ("12.5 %", "fr", False),
    ("0,600 g/L", "fr", True), ("nearly 90%", "en", True), ("0,600 g/L", "en", False),
    ("12.5 %", "en", False), ("1,500 euros", "en", True), ("a \u2014 b", "fr", False),
    ("a \u2013 b", "en", False), (f"90{NB}%", "en", False),
    ("Courriel :", "fr", False), (f"Courriel{NB}:", "fr", True), ("Quoi ?", "fr", False),
    (f"Quoi{NB}?", "fr", True), ("Super !", "fr", False), ("a ; b", "fr", False),
    ("a\u202f; b", "fr", True), ("voir https://exemple.org", "fr", True),
    ("Email :", "en", True),
])
def test_typography(text, lang, ok):
    assert (check_typography(text, lang) == []) is ok


def test_typography_errors_name_the_file(tmp_path):
    with pytest.raises(ContentError, match="alpha.fr.md"):
        load_projects(copy_projects_with(tmp_path, "alpha.fr.md", body="12.5%"), LANGS)


def test_markdown_never_creates_dashes():
    html = render_markdown("## Titre\n\na -- b --- c\n\n- un\n- deux")
    assert "<h2" in html and "<li>" in html
    assert "\u2014" not in html and "\u2013" not in html


@pytest.mark.parametrize("field, value", [
    ("context", "Projet : cadre"), ("tags", ["Mot :"]), ("title", "Titre ?"),
])
def test_stricter_project_fields_are_checked(tmp_path, field, value):
    with pytest.raises(ContentError, match=f"alpha.fr.md.*{field}"):
        load_projects(copy_projects_with(tmp_path, "alpha.fr.md", **{field: value}), LANGS)


def test_link_label_and_figure_alt_are_checked(tmp_path):
    links = [{"label": "Code :", "url": "https://example.org/x"}]
    with pytest.raises(ContentError, match="alpha.fr.md.*link label"):
        load_projects(copy_projects_with(tmp_path, "alpha.fr.md", links=links), LANGS)
    figures = [{"src": "img/x.png", "alt": "Vue ?", "caption": "Légende", "rights": False}]
    with pytest.raises(ContentError, match="alpha.fr.md.*figure alt"):
        load_projects(copy_projects_with(tmp_path / "b", "alpha.fr.md", figures=figures), LANGS)
