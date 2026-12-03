"""Office for National Statistics consumer price inflation: CPI and CPIH annual rates.

Both series come from the ONS MM23 dataset and are published monthly. Each run
reloads the full series, which is small, so ONS revisions are picked up too.
"""

from datetime import date, datetime

from pipeline.http import get

NAME = "ons_inflation"
TABLE = "uk_inflation"
KEYS = ("month", "series")
SCHEMA = [("month", "DATE"), ("series", "STRING"), ("annual_rate_pct", "FLOAT")]

# Our label -> ONS series ID (CDID)
SERIES = {"CPI": "d7g7", "CPIH": "l55o"}
URL = "https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/{cdid}/mm23/data"


def parse(payload: dict, series: str, start: date | None = None) -> list[dict]:
    if "months" not in payload:
        raise ValueError(f"ONS response for {series} has no monthly data")
    rows = []
    for item in payload["months"]:
        value = (item.get("value") or "").strip()
        if not value:
            continue
        month = datetime.strptime(f"{item['year']} {item['month']}", "%Y %B").date()
        if start and month < start.replace(day=1):
            continue
        rows.append({"month": month.isoformat(), "series": series, "annual_rate_pct": float(value)})
    return rows


def fetch(session, settings, start: date | None = None) -> list[dict]:
    rows = []
    for series, cdid in SERIES.items():
        rows += parse(get(session, URL.format(cdid=cdid)).json(), series, start)
    return rows
