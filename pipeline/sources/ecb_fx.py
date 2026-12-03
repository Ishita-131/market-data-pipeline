"""European Central Bank euro foreign exchange reference rates.

The ECB publishes rates for around 30 currencies against the euro on each
working day at about 16:00 CET. Daily runs read the rolling 90-day file, so a
missed run is caught up automatically; backfills read the full history.
"""

from datetime import date

from defusedxml import ElementTree

from pipeline.http import get

NAME = "ecb_fx"
TABLE = "fx_rates"
KEYS = ("date", "currency")
SCHEMA = [("date", "DATE"), ("base", "STRING"), ("currency", "STRING"), ("rate", "FLOAT")]

RECENT_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
HISTORY_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml"
_CUBE = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}Cube"


def parse(xml: bytes | str, start: date | None = None) -> list[dict]:
    root = ElementTree.fromstring(xml)
    rows = []
    for day in root.iter(_CUBE):
        when = day.get("time")
        if when is None:
            continue
        day_date = date.fromisoformat(when)
        if start and day_date < start:
            continue
        for quote in day:
            rows.append(
                {
                    "date": day_date.isoformat(),
                    "base": "EUR",
                    "currency": quote.get("currency"),
                    "rate": float(quote.get("rate")),
                }
            )
    return rows


def fetch(session, settings, start: date | None = None) -> list[dict]:
    needs_history = start is not None and (date.today() - start).days > 85
    url = HISTORY_URL if needs_history else RECENT_URL
    return parse(get(session, url).content, start)
