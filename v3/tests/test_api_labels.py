"""GET /api/v1/labels/{ProductType}/{ProductSN}: success responses, whitelist, identifiers."""

import pytest

from v2.app.models import Label

from .conftest import (
    EXCLUDED_FIELDS_EXPECTED,
    PUBLIC_FIELDS_EXPECTED,
    REAL_RECORDS,
    CountingProvider,
    make_record,
    provider_for,
    write_json,
)

URL = "/api/v1/labels/{}/{}"
REAL_IDS = [f"{r['product_type']}/{r['product_sn']}" for r in REAL_RECORDS]


def expected_public(record: dict) -> dict:
    """The approved public view of one source record: the 26 fields, missing key -> null."""
    return {f: record.get(f) for f in PUBLIC_FIELDS_EXPECTED}


def test_real_data_has_records():
    # The parametrized tests below cover every record of the real products.json (served from a temporary copy).
    assert len(REAL_RECORDS) >= 1
    assert len({(r["product_type"], r["product_sn"]) for r in REAL_RECORDS}) == len(REAL_RECORDS)


@pytest.mark.parametrize("record", REAL_RECORDS, ids=REAL_IDS)
def test_every_real_record_is_served_exactly(real_client, record):
    r = real_client.get(URL.format(record["product_type"], record["product_sn"]))
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    body = r.json()
    assert set(body) == {"ok", "api_version", "data"}
    assert body["ok"] is True and body["api_version"] == "v1"
    assert body["data"] == expected_public(record)
    assert set(body["data"]) == set(PUBLIC_FIELDS_EXPECTED)
    for f in EXCLUDED_FIELDS_EXPECTED:
        assert f not in body["data"] and f not in body and f'"{f}"' not in r.text


@pytest.mark.parametrize("record", REAL_RECORDS, ids=REAL_IDS)
def test_real_record_source_keys_outside_whitelist_are_not_returned(real_client, record):
    r = real_client.get(URL.format(record["product_type"], record["product_sn"]))
    hidden = set(record) - set(PUBLIC_FIELDS_EXPECTED)
    assert hidden <= set(EXCLUDED_FIELDS_EXPECTED)
    assert not hidden & set(r.json()["data"])


def test_whitelist_covers_every_v2_model_field():
    # Every V2 model field is either public or explicitly excluded; a new V2 field makes this fail (review needed)
    # and is not returned meanwhile (see test_api_schema.test_extended_model_field_is_not_returned).
    assert set(PUBLIC_FIELDS_EXPECTED) | set(EXCLUDED_FIELDS_EXPECTED) == set(Label.model_fields)
    assert not set(PUBLIC_FIELDS_EXPECTED) & set(EXCLUDED_FIELDS_EXPECTED)
    assert len(PUBLIC_FIELDS_EXPECTED) == 26 and len(Label.model_fields) == 28


def test_same_sn_under_other_type(client):
    a = client.get(URL.format("FIA01", "9875513-04158")).json()["data"]
    b = client.get(URL.format("TEST02", "9875513-04158")).json()["data"]
    assert (a["product_type"], a["voltage"]) == ("FIA01", "3.6")
    assert (b["product_type"], b["voltage"], b["label_date"]) == ("TEST02", "99.125", "2027-01-15")


@pytest.mark.parametrize("product_type,product_sn", [
    ("fia01", "9875513-04158"),        # lookup is case sensitive (same as V2)
    ("Fia01", "9875513-04158"),
    ("FIA01", "9875513-04199"),        # valid identifier, no such product
    ("NOPE", "9875513-04158"),
])
def test_unknown_product_is_404(client, product_type, product_sn):
    r = client.get(URL.format(product_type, product_sn))
    assert r.status_code == 404
    assert r.json() == {"ok": False, "error": {"code": "PRODUCT_NOT_FOUND", "message": "Product not found"}}


INVALID_IDENTIFIERS = [
    ("FIA_01", "9875513-04158"),
    ("FIA01", "9875513.04158"),
    ("FIA01", "9875513 04158"),
    ("FIA01", "%20"),
    ("FIA01", "a" * 65),
    ("a" * 65, "9875513-04158"),
    ("ＦＩＡ01", "9875513-04158"),        # full-width letters
    ("FIA01", "9875513-04158%00"),
    ("FIA01", "%3Cscript%3E"),
    ("FIA01", "'or'1'='1"),
]


@pytest.mark.parametrize("product_type,product_sn", INVALID_IDENTIFIERS)
def test_invalid_identifier_is_404_without_reading_data(product_type, product_sn, tmp_path):
    from fastapi.testclient import TestClient

    from v3.app.main import create_app

    counting = CountingProvider(provider_for(write_json(tmp_path / "p.json", [make_record()])))
    with TestClient(create_app(counting)) as c:
        before = counting.get_calls
        r = c.get(URL.format(product_type, product_sn))
        assert r.status_code == 404
        # fixed body: the request values are never echoed
        assert r.json() == {"ok": False, "error": {"code": "PRODUCT_NOT_FOUND", "message": "Product not found"}}
        assert counting.get_calls == before == 0


@pytest.mark.parametrize("product_type,product_sn", INVALID_IDENTIFIERS[:3])
def test_invalid_identifier_does_not_touch_the_data_file(product_type, product_sn, tmp_path):
    # Data file deleted after startup: a valid key gives 503, an invalid identifier still gives 404 (file never read).
    from fastapi.testclient import TestClient

    from v3.app.main import create_app

    f = write_json(tmp_path / "p.json", [make_record()])
    with TestClient(create_app(provider_for(f))) as c:
        f.unlink()
        assert c.get(URL.format("FIA01", "9875513-04158")).status_code == 503
        r = c.get(URL.format(product_type, product_sn))
        assert r.status_code == 404 and r.json()["error"]["code"] == "PRODUCT_NOT_FOUND"


def test_identifier_limits_64_ok(tmp_path):
    from fastapi.testclient import TestClient

    from v3.app.main import create_app

    long_sn = "A-" + "9" * 62
    f = write_json(tmp_path / "p.json", [make_record(product_sn=long_sn)])
    with TestClient(create_app(provider_for(f))) as c:
        assert c.get(URL.format("FIA01", long_sn)).json()["data"]["product_sn"] == long_sn


def test_query_string_is_ignored(client):
    a = client.get(URL.format("FIA01", "9875513-04158"))
    b = client.get(URL.format("FIA01", "9875513-04158") + "?lang=zh-TW&fields=ul_number&debug=1")
    assert a.status_code == b.status_code == 200
    assert a.json() == b.json()
    assert "ul_number" not in b.json()["data"]
