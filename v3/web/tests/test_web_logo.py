"""L2-A3: official ETICA logos (header = ETICA + 明曜科技, footer = ETICA only).

The SVGs carry the vector paths of the official PDF Etica_LOGO_202411 (page 1) unchanged; the colour is the official
web colour #00AEEF (PDF page 2: RGB 0/174/239). These tests pin the files, their safety and how the page uses them.
"""
import hashlib
import re

import pytest

from v3.web.site import ASSET_TYPES, CONTENT_SECURITY_POLICY

from .conftest import ASSETS, PAGE

LOGOS = {
    # name: (sha256, viewBox width, viewBox height, number of paths)
    "etica-logo-combined.svg": ("165bad459b637af04f3c22c906a7445fc7a6aadc3785f823f447a8bc55c0a501", 234.001, 84.865, 24),
    "etica-logo.svg": ("bc3abd26fec8fb94f42a0f9e77b87f56f6545b8bd61925a4a74a2caff86a5134", 86.58, 18.468, 6),
}
ACTIVE = re.compile(r"<script|<style|<foreignObject|<image|<use|<a[\s>]|\bon[a-z]+\s*=|href|url\(|@import|javascript:|data:",
                    re.IGNORECASE)


@pytest.mark.parametrize("name", sorted(LOGOS))
def test_logo_file_is_pinned(name):
    assert hashlib.sha256((ASSETS / name).read_bytes()).hexdigest() == LOGOS[name][0]


@pytest.mark.parametrize("name", sorted(LOGOS))
def test_logo_svg_has_no_active_content(name):
    text = (ASSETS / name).read_text(encoding="utf-8")
    assert not ACTIVE.search(text)
    assert text.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ')
    assert set(re.findall(r"<([a-zA-Z]+)", text)) == {"svg", "title", "g", "path"}
    assert "\r" not in text and not text.startswith("﻿")


@pytest.mark.parametrize("name", sorted(LOGOS))
def test_logo_colour_and_aspect_ratio(name):
    text = (ASSETS / name).read_text(encoding="utf-8")
    _, w, h, paths = LOGOS[name]
    assert re.findall(r'fill="([^"]+)"', text) == ["#00AEEF"]      # one brand colour, nothing else
    assert f'viewBox="0 0 {w:g} {h:g}"' in text and f'width="{w:g}" height="{h:g}"' in text
    assert "preserveAspectRatio" not in text                       # default = keep the ratio
    assert text.count("<path ") == paths


@pytest.mark.parametrize("name", sorted(LOGOS))
def test_logo_is_whitelisted_and_served(site_client, name):
    assert ASSET_TYPES[name] == "image/svg+xml"
    r = site_client.get(f"/v3-assets/{name}")
    assert r.status_code == 200 and r.headers["content-type"] == "image/svg+xml"
    assert r.content == (ASSETS / name).read_bytes()
    assert r.headers["x-content-type-options"] == "nosniff"


def test_page_uses_the_logos_with_alt_text():
    page = PAGE.read_text(encoding="utf-8")
    assert ('<div class="brand" id="brand"><img class="brand-logo" src="/v3-assets/etica-logo-combined.svg" '
            'alt="ETICA 明曜科技" width="132" height="48"></div>') in page
    assert ('<div class="brand small"><img class="brand-logo-footer" src="/v3-assets/etica-logo.svg" '
            'alt="ETICA" width="94" height="20"></div>') in page
    assert len(re.findall(r"<img ", page)) == 2
    assert 'id="subtitle">Digital Product Label<' in page and 'id="footer-text">Digital Product Label System<' in page


def test_csp_not_relaxed_for_the_logos():
    assert "img-src 'self';" in CONTENT_SECURITY_POLICY
    assert "data:" not in CONTENT_SECURITY_POLICY and "*" not in CONTENT_SECURITY_POLICY
