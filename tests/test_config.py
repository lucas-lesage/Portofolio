import pytest

from tests.conftest import ROOT, write_config
from portfolio.config import load_config
from portfolio.errors import ContentError


def test_real_config_loads():
    config = load_config(ROOT / "content/site.yaml")
    assert config.languages == ("fr", "en")
    assert config.base_url == "/"
    assert config.cv["enabled"] is False


@pytest.mark.parametrize(
    "raw, expected",
    [("", "/"), ("/", "/"), ("/Portofolio", "/Portofolio/"), ("Portofolio/", "/Portofolio/")],
)
def test_base_url_is_normalised(raw, expected):
    config = load_config(ROOT / "content/site.yaml", base_url_override=raw)
    assert config.base_url == expected


def test_missing_slug_is_reported(tmp_path):
    with pytest.raises(ContentError, match="projects.*en"):
        load_config(write_config(tmp_path, pages={"projects": {"fr": "projets"}}))


def test_ui_keys_must_match(tmp_path):
    ui = {"fr": {"site_title": "x", "nav_skills": "y"}, "en": {"site_title": "x"}}
    with pytest.raises(ContentError, match="ui.*nav_skills"):
        load_config(write_config(tmp_path, ui=ui))


def test_ui_typography_is_checked(tmp_path):
    ui = {"fr": {"site_title": "Titre :"}, "en": {"site_title": "Title"}}
    with pytest.raises(ContentError, match=r"site.yaml.*ui\.fr\.site_title"):
        load_config(write_config(tmp_path, ui=ui))
