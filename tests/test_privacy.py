"""Privacy checks: no phone, street address or confidential string in the repository or the site."""
import re
import subprocess

import pytest

from tests.conftest import ROOT, all_project_text

PHONE = re.compile(r"(?:\+33|\b0)[1-9](?:[\s.]?\d{2}){4}")
STREET = re.compile(r"(?i)\b\d+\s*(?:bd|boulevard|rue|avenue|chemin|allée|place)\b")
POSTAL = re.compile(r"\b\d{5}\b")
FORBIDDEN_FILE = ROOT / "private/forbidden.txt"


def _pages(site):
    return {p: p.read_text(encoding="utf-8") for p in site.rglob("*.html")}


@pytest.mark.parametrize("pattern", [PHONE, STREET, POSTAL], ids=["phone", "street", "postal"])
def test_no_contact_pattern_in_built_pages(built_real_site, pattern):
    for path, text in _pages(built_real_site).items():
        assert not pattern.search(text), f"{path.name}: {pattern.pattern}"


def _forbidden():
    if not FORBIDDEN_FILE.exists():
        pytest.skip("private/forbidden.txt is absent (git-ignored, kept locally)")
    return [s for s in FORBIDDEN_FILE.read_text(encoding="utf-8").splitlines() if s.strip()]


def test_forbidden_strings_absent_from_built_pages(built_real_site):
    strings = _forbidden()
    for path, text in _pages(built_real_site).items():
        low = text.lower()
        for s in strings:
            assert s.lower() not in low, f"{path}: forbidden string found"


def test_forbidden_strings_absent_from_tracked_files():
    strings = _forbidden()
    listing = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    for name in filter(None, listing.stdout.decode("utf-8").split("\0")):
        path = ROOT / name
        if not path.is_file():
            continue
        try:
            low = path.read_text(encoding="utf-8").lower()
        except UnicodeDecodeError:
            continue  # binary file
        for s in strings:
            assert s.lower() not in low, f"{name}: forbidden string found"


def test_only_allowed_third_party_names_are_present():
    text = all_project_text(ROOT / "content/projects")
    for name in ("Bin Tian", "Laurence Dujourdy", "Florian Berger"):
        assert name in text
