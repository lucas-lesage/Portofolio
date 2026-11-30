import pytest
from PIL import Image, ImageChops

from tests.conftest import make_white_png
from tools.watermark import watermark_image


def test_watermark_changes_pixels_not_size(tmp_path):
    src = make_white_png(tmp_path / "a.png", (800, 500)); dest = tmp_path / "out/a.png"
    watermark_image(src, dest)
    a, b = Image.open(src), Image.open(dest)
    assert a.size == b.size and ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox() is not None


def test_source_is_left_untouched(tmp_path):
    src = make_white_png(tmp_path / "a.png", (400, 300)); before = src.read_bytes()
    watermark_image(src, tmp_path / "b.png")
    assert src.read_bytes() == before


@pytest.mark.parametrize("bad", [0, -0.1, 1.5])
def test_opacity_bounds(tmp_path, bad):
    with pytest.raises(ValueError):
        watermark_image(make_white_png(tmp_path / "a.png", (10, 10)), tmp_path / "b.png", opacity=bad)
