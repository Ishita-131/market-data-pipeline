import json
from datetime import date

import pytest
from conftest import FakeSession, fixture_bytes

from pipeline.sources import ons_inflation


def payload():
    return json.loads(fixture_bytes("ons_cpi.json"))


def test_parse_builds_month_dates_and_skips_unpublished_months():
    rows = ons_inflation.parse(payload(), "CPI")
    assert rows[-1] == {"month": "2026-10-01", "series": "CPI", "annual_rate_pct": 3.6}
    assert len(rows) == 3


def test_parse_respects_the_start_month():
    rows = ons_inflation.parse(payload(), "CPI", start=date(2026, 9, 15))
    assert [r["month"] for r in rows] == ["2026-09-01", "2026-10-01"]


def test_parse_rejects_a_response_without_monthly_data():
    with pytest.raises(ValueError):
        ons_inflation.parse({"years": []}, "CPI")


def test_fetch_loads_both_cpi_and_cpih(settings):
    session = FakeSession({"/timeseries/": fixture_bytes("ons_cpi.json")})
    rows = ons_inflation.fetch(session, settings)
    assert {r["series"] for r in rows} == {"CPI", "CPIH"}
    assert any("/d7g7/" in url for url, _ in session.calls)
    assert any("/l55o/" in url for url, _ in session.calls)
