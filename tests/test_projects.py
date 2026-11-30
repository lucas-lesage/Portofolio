"""Tests for the real project pages."""
from portfolio.content import load_projects
from tests.conftest import ROOT, all_project_text

SLUGS = ["lincoln-proteases", "cassis-precipitation", "nir-flour-classification",
         "single-malt-entrep", "reussite-python", "latex-arithmetic"]


def test_six_projects_in_both_languages():
    projects = load_projects(ROOT / "content/projects", ("fr", "en"))
    assert [p.slug for p in projects["fr"]] == SLUGS
    assert [p.slug for p in projects["en"]] == SLUGS
    assert [p.featured for p in projects["fr"]] == [True, True, True, False, False, False]


def test_lincoln_figures_carry_rights(built_real_site):
    html = (built_real_site / "fr/projets/lincoln-proteases/index.html").read_text()
    assert html.count("Données non publiées") >= 2 and "img/lincoln/fig3-bentonite.png" in html
    assert html.count("Données non publiées") == 3


def test_only_allowed_third_party_names():
    text = all_project_text(ROOT / "content/projects")
    assert "Bin Tian" in text and "Laurence Dujourdy" in text and "Florian Berger" in text
    for name in ("REDACTED", "REDACTED", "REDACTED", "REDACTED", "REDACTED",
                 "REDACTED", "REDACTED", "REDACTED"):
        assert name not in text


def test_home_features_three_projects(built_real_site):
    html = (built_real_site / "en/index.html").read_text()
    assert all(f"/en/projects/{s}/" in html for s in ["lincoln-proteases", "cassis-precipitation", "nir-flour-classification"])


def test_project_pages_have_the_six_sections(built_real_site):
    for slug in SLUGS:
        fr = (built_real_site / f"fr/projets/{slug}/index.html").read_text()
        en = (built_real_site / f"en/projects/{slug}/index.html").read_text()
        for heading in ("Contexte", "Objectif", "Ma contribution", "Méthodes et techniques",
                        "Résultats", "Compétences mobilisées"):
            assert f"<h2>{heading}</h2>" in fr
        for heading in ("Context", "Objective", "My contribution", "Methods and techniques",
                        "Results", "Skills used"):
            assert f"<h2>{heading}</h2>" in en


def test_figures_come_with_the_results_before_skills(built_real_site):
    from portfolio.content import FIGURES_MARKER
    for path, skills in (("fr/projets/lincoln-proteases", "Compétences mobilisées"),
                         ("en/projects/lincoln-proteases", "Skills used"),
                         ("fr/projets/reussite-python", "Compétences mobilisées")):
        html = (built_real_site / path / "index.html").read_text()
        assert html.index("<figure") < html.index(f"<h2>{skills}</h2>")
        assert FIGURES_MARKER not in html and "figures -->" not in html


def test_project_without_marker_renders_figures_after_body(tmp_path):
    from portfolio.build import build_site
    from tests.conftest import fixture_paths
    build_site(fixture_paths(), tmp_path)
    html = (tmp_path / "fr/projets/alpha/index.html").read_text()
    assert "<figure" in html and "figures -->" not in html
    assert html.index("</h2>") < html.index("<figure") or "<h2>" not in html
