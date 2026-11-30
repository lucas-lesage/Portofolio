from conftest import ROOT
from portfolio.config import load_config
from portfolio.urls import (
    absolute_url,
    asset_href,
    href,
    page_route,
    project_route,
    route_to_file,
)


def test_routes():
    c = load_config(ROOT / "content/site.yaml")
    assert page_route(c, "home", "fr") == "fr/"
    assert page_route(c, "projects", "fr") == "fr/projets/"
    assert page_route(c, "background", "en") == "en/background/"
    assert project_route(c, "lincoln-proteases", "en") == "en/projects/lincoln-proteases/"


def test_href_follows_base_url():
    c = load_config(ROOT / "content/site.yaml", base_url_override="/Portofolio/")
    assert href(c, "fr/projets/") == "/Portofolio/fr/projets/"
    assert asset_href(c, "css/base.css") == "/Portofolio/assets/css/base.css"
    assert absolute_url(c, "en/") == "https://lucas-lesage.github.io/Portofolio/en/"


def test_route_to_file(tmp_path):
    assert route_to_file(tmp_path, "fr/projets/") == tmp_path / "fr/projets/index.html"
