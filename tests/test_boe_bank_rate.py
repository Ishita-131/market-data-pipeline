from datetime import date

import pytest
from conftest import FakeSession, fixture_bytes

from pipeline.sources import boe_bank_rate


def test_parse_reads_dates_and_rates_and_skips_blank_lines():
    rows = boe_bank_rate.parse(fixture_bytes("boe_sample.csv").decode())
    assert rows == [
        {"date": "2026-10-01", "rate_pct": 3.75},
        {"date": "2026-10-02", "rate_pct": 3.75},
        {"date": "2026-11-06", "rate_pct": 3.5},
    ]


def test_parse_rejects_a_non_csv_response():
    with pytest.raises(ValueError, match="not the expected CSV"):
        boe_bank_rate.parse("<html><body>Access denied</body></html>")


def test_fetch_asks_for_the_series_from_the_start_date(settings):
    session = FakeSession({"bankofengland": fixture_bytes("boe_sample.csv")})
    boe_bank_rate.fetch(session, settings, start=date(2026, 10, 1))
    params = session.calls[0][1]
    assert params["SeriesCodes"] == "IUDBEDR"
    assert params["Datefrom"] == "01/Oct/2026"
