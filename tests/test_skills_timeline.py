"""Tests for the real skills and timeline content and their pages."""
from portfolio.content import check_typography, load_localized_yaml, load_projects
from tests.conftest import ROOT, iter_strings


def test_skill_project_links_exist():
    data = load_localized_yaml(ROOT / "content/skills.yaml", ("fr", "en"))
    slugs = {p.slug for p in load_projects(ROOT / "content/projects", ("fr", "en"))["fr"]}
    linked = {s for g in data["fr"]["groups"] for f in g["families"] for i in f["items"] for s in i.get("projects", [])}
    assert linked and linked <= slugs


def test_key_techniques_listed(built_real_site):
    html = (built_real_site / "en/skills/index.html").read_text()
    for t in ["HPLC-UV", "HPLC-FLD", "GC-MS", "LC-MS", "SPME", "FTIR", "AAS", "GraphPad Prism 11", "MetaboAnalyst", "TensorFlow"]:
        assert t in html


def test_timeline_order_and_bounds():
    data = load_localized_yaml(ROOT / "content/timeline.yaml", ("fr", "en"))
    entries = data["fr"]["entries"]
    assert "2026-2027" in entries[0]["period"] and "2021-2022" in entries[-1]["period"]
    assert {e["kind"] for e in entries} <= {"education", "experience", "project", "distinction"}


def test_timeline_pages_render_all_entries(built_real_site):
    for page in ("fr/parcours", "en/background"):
        html = (built_real_site / page / "index.html").read_text()
        assert html.count('<li class="timeline-') == 12


def test_texts_pass_typography_and_have_no_dashes():
    for name in ("skills", "timeline"):
        data = load_localized_yaml(ROOT / f"content/{name}.yaml", ("fr", "en"))
        for lang in ("fr", "en"):
            for s in iter_strings(data[lang]):
                assert check_typography(s, lang) == []
                assert chr(0x2014) not in s and chr(0x2013) not in s
