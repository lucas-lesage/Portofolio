"""Whole-site checks on the real content."""
import pytest

from portfolio.build import SitePaths, build_site
from tests.conftest import ROOT
from tests.sitecheck import check_site


@pytest.mark.parametrize("base", ["/", "/Portofolio/"])
def test_real_site_links(tmp_path, base):
    build_site(SitePaths.from_root(ROOT), tmp_path, base_url=base)
    assert check_site(tmp_path, base) == []


def test_no_private_data_in_output(built_real_site):
    text = "\n".join(p.read_text(encoding="utf-8") for p in built_real_site.rglob("*.html"))
    assert "+33" not in text and "REDACTED" not in text and chr(0x2014) not in text
    assert chr(0x2013) not in text
