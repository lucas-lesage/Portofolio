"""Tests for the real home page content and its rendering."""
import re

import yaml

from portfolio.build import build_site
from portfolio.content import check_typography, load_localized_yaml
from tests.conftest import ROOT, fixture_paths_with_featured, iter_strings


def test_home_shows_seeking_and_contact(built_real_site):
    fr = (built_real_site / "fr/index.html").read_text()
    assert "15 mars 2027" in fr and 'id="contact"' in fr and "lucas.lesage@agrosupdijon.fr" in fr
    assert "+33" not in fr and "REDACTED" not in fr
    en = (built_real_site / "en/index.html").read_text()
    assert "15 March 2027" in en


def test_real_texts_pass_typography():
    data = load_localized_yaml(ROOT / "content/home.yaml", ("fr", "en"))
    for lang in ("fr", "en"):
        assert all(check_typography(s, lang) == [] for s in iter_strings(data[lang]))


def test_real_home_shows_featured_and_hides_cv(built_real_site):
    fr = (built_real_site / "fr/index.html").read_text()
    assert "Projets mis en avant" in fr
    assert "Télécharger le CV" not in fr


def test_featured_section_renders_when_not_empty(tmp_path):
    build_site(fixture_paths_with_featured(tmp_path / "src", ["alpha"]), tmp_path / "out")
    html = (tmp_path / "out/fr/index.html").read_text()
    assert "Projets mis en avant" in html and "/fr/projets/alpha/" in html


def test_french_punctuation_uses_no_break_space():
    config = yaml.safe_load((ROOT / "content/site.yaml").read_text(encoding="utf-8"))
    for text in iter_strings(config["ui"]["fr"]):
        assert not re.search(r"[^ \s][:;?!]", text.replace("https://", "")), text
        assert not re.search(r"«(?! )|(?<! )»", text), text


def test_ui_identical_in_fixture():
    real = yaml.safe_load((ROOT / "content/site.yaml").read_text(encoding="utf-8"))["ui"]
    fix = yaml.safe_load(
        (ROOT / "tests/fixtures/site/content/site.yaml").read_text(encoding="utf-8"))["ui"]
    assert real == fix


def test_featured_section_absent_when_empty(tmp_path):
    build_site(fixture_paths_with_featured(tmp_path / "src", []), tmp_path / "out")
    for lang, heading in (("fr", "Projets mis en avant"), ("en", "Featured projects")):
        html = (tmp_path / f"out/{lang}/index.html").read_text()
        assert heading not in html
