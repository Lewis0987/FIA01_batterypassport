"""C0: font loading, glyph coverage, measurement, wrapping and shrinking."""

import shutil

import pytest

from labelgen.app.errors import FontUnavailableError
from labelgen.app.fonts import LabelFont, read_cmap
from labelgen.app.textfit import fit_single_line, size_steps, split_units, wrap


def test_font_loaded(font):
    assert font.family == "Noto Sans TC" and font.variable
    for ch in "ETICA FIA01 9875513-04158 N/A NONE 型號料號製造商（）—·":
        assert ord(ch) in font.codepoints
    # variable font default instance is Thin; Regular and Bold must really be applied
    assert font.width_mm("ETICA", 10, "Bold") > font.width_mm("ETICA", 10, "Regular")


def test_missing_font_file(tmp_path):
    with pytest.raises(FontUnavailableError):
        LabelFont(tmp_path / "nope.ttf")


def test_not_a_font(tmp_path):
    p = tmp_path / "fake.ttf"
    p.write_bytes(b"this is not a font")
    with pytest.raises(FontUnavailableError):
        LabelFont(p)


def test_font_index_out_of_range(font, tmp_path):
    with pytest.raises(FontUnavailableError):
        LabelFont(font.path, index=1)  # a single .ttf has only index 0
    with pytest.raises(FontUnavailableError):
        read_cmap(b"ttcf" + b"\x00\x01\x00\x00" + b"\x00\x00\x00\x01" + b"\x00\x00\x00\x10", index=3)


def test_font_path_is_configurable(font, tmp_path):
    copy = tmp_path / "copy.ttf"
    shutil.copyfile(font.path, copy)
    other = LabelFont(copy)
    assert other.sha256 == font.sha256 and other.width_mm("型號 Model", 3) == font.width_mm("型號 Model", 3)


def test_missing_glyphs(font):
    assert font.missing("MOCK-長型號-LONG （模擬） Demo") == ()
    assert font.missing("Demo \U0001F600 x \U0001F600") == ("\U0001F600",)


def test_width_scales_with_size(font):
    assert font.width_mm("9875513-04158", 4.0) == pytest.approx(2 * font.width_mm("9875513-04158", 2.0))
    assert font.extent_mm("A/B", 3.0) >= font.width_mm("A/B", 3.0)
    assert font.width_mm("長", 3.0) == pytest.approx(3.0)  # CJK ideographs are one em wide


def test_split_units_break_rules():
    assert split_units("MOCK-PN-0162.ABC/REV") == ["MOCK-", "PN-", "0162.", "ABC/", "REV"]
    assert split_units("Demo Place A") == ["Demo ", "Place ", "A"]
    assert split_units("示範製造") == ["示", "範", "製", "造"]
    # closing punctuation never starts a line, opening bracket never ends one
    assert split_units("虛構）") == ["虛", "構）"]
    assert split_units("A（Mock") == ["A", "（Mock"]
    assert split_units("ABCDEFGHIJ") == ["ABCDEFGHIJ"]


@pytest.mark.parametrize("text", [
    "示範製造股份有限公司 Demo Manufacturing Ltd.（Mock Data，虛構）",
    "MOCK-PN-0162.ABCDEFGHIJKLMNOPQRSTUV/REV-0001-LONG-PART-NUMBER",
    "Demo Manufacturer Co. (Mock Data)",
])
def test_wrap_keeps_every_character(font, text):
    lines = wrap(font, text, 42.0, 2.6, "Bold", 10)  # widest unbreakable unit "ABC...V/" is about 38 mm
    assert lines is not None and len(lines) > 1
    assert "".join(lines).replace(" ", "") == text.replace(" ", "")  # only spaces at breaks may go
    assert text.count(" ") - "".join(lines).count(" ") <= len(lines) - 1
    assert all(font.extent_mm(l, 2.6, "Bold") <= 42.0 for l in lines)


def test_wrap_refuses_instead_of_cutting(font):
    assert wrap(font, "A" * 40, 20.0, 2.6, "Regular", 5) is None        # unbreakable and too wide
    assert wrap(font, "示範" * 20, 10.0, 2.6, "Regular", 2) is None      # needs more than 2 lines
    assert wrap(font, "FIA01", 20.0, 2.6, "Regular", 1) == ("FIA01",)


def test_size_steps_and_single_line_fit(font):
    assert size_steps(2.6, 2.0) == [2.6, 2.5, 2.4, 2.3, 2.2, 2.1, 2.0]
    assert fit_single_line(font, "FIA01", 59.0, 5.0, 2.0, "Bold") == 5.0
    s = fit_single_line(font, "W" * 30, 59.0, 5.0, 2.0, "Bold")
    assert s is not None and 2.0 <= s < 5.0 and font.extent_mm("W" * 30, s, "Bold") <= 59.0
    assert fit_single_line(font, "W" * 64, 59.0, 5.0, 2.0, "Bold") is None
