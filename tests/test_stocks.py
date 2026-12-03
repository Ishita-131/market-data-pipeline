import json
from dataclasses import replace

import pytest
from conftest import FakeSession, fixture_bytes

from pipeline.sources import stocks


def test_parse_reads_prices_and_volume():
    rows = stocks.parse(json.loads(fixture_bytes("alpha_vantage_daily.json")), "LLOY.LON")
    assert rows[0] == {
        "date": "2026-12-02",
        "symbol": "LLOY.LON",
        "open": 64.10,
        "high": 65.02,
        "low": 63.88,
        "close": 64.76,
        "volume": 151234567,
    }


def test_parse_raises_on_rate_limit_notice():
    with pytest.raises(stocks.AlphaVantageError, match="rate limit"):
        stocks.parse(json.loads(fixture_bytes("alpha_vantage_limit.json")), "LLOY.LON")


def test_fetch_pauses_between_symbols(settings):
    session = FakeSession({"alphavantage": fixture_bytes("alpha_vantage_daily.json")})
    pauses = []
    rows = stocks.fetch(session, settings, sleep=pauses.append)
    assert pauses == [stocks.PAUSE_SECONDS]  # two symbols, one pause
    assert {r["symbol"] for r in rows} == {"LLOY.LON", "BARC.LON"}


def test_fetch_requires_an_api_key(settings):
    with pytest.raises(stocks.AlphaVantageError, match="ALPHA_VANTAGE_API_KEY"):
        stocks.fetch(FakeSession({}), replace(settings, alpha_vantage_api_key=None))


def test_http_errors_never_include_the_api_key(settings):
    with pytest.raises(Exception) as error:
        stocks.fetch(FakeSession({}), settings, sleep=lambda _: None)
    assert "secret-key" not in str(error.value)
