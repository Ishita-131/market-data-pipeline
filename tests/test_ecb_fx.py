from datetime import date, timedelta

from conftest import FakeSession, fixture_bytes

from pipeline.sources import ecb_fx


def test_parse_reads_every_day_and_currency():
    rows = ecb_fx.parse(fixture_bytes("ecb_sample.xml"))
    assert len(rows) == 6
    assert rows[0] == {"date": "2026-12-02", "base": "EUR", "currency": "USD", "rate": 1.0856}
    assert {r["currency"] for r in rows} == {"USD", "JPY", "GBP"}


def test_parse_skips_days_before_start():
    rows = ecb_fx.parse(fixture_bytes("ecb_sample.xml"), start=date(2026, 12, 2))
    assert {r["date"] for r in rows} == {"2026-12-02"}


def test_daily_run_uses_the_90_day_file(settings):
    session = FakeSession({"eurofxref": fixture_bytes("ecb_sample.xml")})
    ecb_fx.fetch(session, settings)
    assert session.calls[0][0] == ecb_fx.RECENT_URL


def test_old_backfill_uses_the_full_history(settings):
    session = FakeSession({"eurofxref": fixture_bytes("ecb_sample.xml")})
    ecb_fx.fetch(session, settings, start=date.today() - timedelta(days=400))
    assert session.calls[0][0] == ecb_fx.HISTORY_URL
