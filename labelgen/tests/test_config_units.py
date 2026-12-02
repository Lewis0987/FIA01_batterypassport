"""C0: settings, limits and mm / DPI conversion."""

import pytest

from labelgen.app import config
from labelgen.app.config import LabelGenConfig
from labelgen.app.errors import ConfigError, FontUnavailableError, InvalidRequestError
from labelgen.app.templates import TEMPLATE_B
from labelgen.app.units import check_dpi, mm_to_pt, mm_to_px, px_to_mm
from tools import gen_qr

from .conftest import V2_DATA


def test_defaults():
    cfg = LabelGenConfig.from_env({})
    assert cfg.base_url == "http://localhost:8001"
    assert cfg.data_file == V2_DATA
    assert cfg.font_path == config.DEFAULT_FONT_PATH and cfg.font_index == 0
    assert cfg.validate() is cfg


def test_gen_qr_cli_defaults_unchanged():
    # D5: the label generator has its own default; the CLI keeps http://localhost:8000.
    assert gen_qr.DEFAULT_BASE_URL == "http://localhost:8000"
    assert gen_qr.resolve_base_url(None, {}) == "http://localhost:8000"
    assert gen_qr.BASE_URL_ENV == "FIA01_BASE_URL" != config.BASE_URL_ENV
    # the CLI env var does not change the label generator default
    assert LabelGenConfig.from_env({"FIA01_BASE_URL": "http://10.0.0.1:8000"}).base_url == "http://localhost:8001"


def test_env_overrides(tmp_path):
    f = tmp_path / "data.json"
    f.write_text("[]", encoding="utf-8")
    cfg = LabelGenConfig.from_env({config.DATA_FILE_ENV: str(f), config.FONT_ENV: "  ",
                                   config.BASE_URL_ENV: "http://192.168.1.10:8001"})
    assert cfg.data_file == f and cfg.font_path == config.DEFAULT_FONT_PATH
    assert cfg.base_url == "http://192.168.1.10:8001"


def test_invalid_settings(tmp_path):
    with pytest.raises(ConfigError):
        LabelGenConfig.from_env({config.DATA_FILE_ENV: str(tmp_path / "missing.json")}).validate()
    with pytest.raises(FontUnavailableError):
        LabelGenConfig.from_env({config.FONT_ENV: str(tmp_path / "missing.ttf")}).validate()
    with pytest.raises(InvalidRequestError):
        LabelGenConfig.from_env({config.BASE_URL_ENV: "ftp://x"}).validate()
    with pytest.raises(ConfigError):
        LabelGenConfig.from_env({"FIA01_LABELGEN_FONT_INDEX": "-1"})


@pytest.mark.parametrize("dpi, w, h", [(203, 799, 639), (300, 1181, 945), (600, 2362, 1890)])
def test_template_b_pixels(dpi, w, h):
    assert (mm_to_px(TEMPLATE_B.width_mm, dpi), mm_to_px(TEMPLATE_B.height_mm, dpi)) == (w, h)


def test_mm_px_pt():
    assert mm_to_px(25.4, 300) == 300 and mm_to_px(0, 300) == 0
    assert mm_to_px(25.4 / 300 * 0.5, 300) == 1  # half pixel rounds up
    assert px_to_mm(300, 300) == pytest.approx(25.4)
    assert mm_to_pt(25.4) == pytest.approx(72) and mm_to_pt(100) == pytest.approx(283.4646, abs=1e-4)
    for dpi in config.ALLOWED_DPI:
        for mm in (0.5, 3.0, 32.0, 80.0, 100.0):
            assert abs(px_to_mm(mm_to_px(mm, dpi), dpi) - mm) <= 25.4 / dpi / 2 + 1e-9


@pytest.mark.parametrize("dpi", [203, 300, 600])
def test_allowed_dpi(dpi):
    assert check_dpi(dpi) == dpi


@pytest.mark.parametrize("dpi", [72, 150, 1200, 300.0, "300", True, None])
def test_rejected_dpi(dpi):
    with pytest.raises(InvalidRequestError):
        check_dpi(dpi)


def test_limits_cover_template_b():
    assert config.LABEL_MM_MIN <= TEMPLATE_B.width_mm <= config.LABEL_MM_MAX
    assert mm_to_px(TEMPLATE_B.width_mm, 600) * mm_to_px(TEMPLATE_B.height_mm, 600) <= config.MAX_OUTPUT_PIXELS
    assert config.MIN_FONT_MM == 2.0 and TEMPLATE_B.field_min_size == 2.0
