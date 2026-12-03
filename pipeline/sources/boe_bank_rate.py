"""Bank of England official Bank Rate (series IUDBEDR), one value per working day."""

import csv
import io
from datetime import date, datetime, timedelta

from pipeline.http import get

NAME = "boe_bank_rate"
TABLE = "uk_bank_rate"
KEYS = ("date",)
SCHEMA = [("date", "DATE"), ("rate_pct", "FLOAT")]

URL = "https://www.bankofengland.co.uk/boeapps/database/_iadb-fromshowcolumns.asp"
SERIES = "IUDBEDR"
DEFAULT_LOOKBACK_DAYS = 30


def parse(csv_text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames or SERIES not in reader.fieldnames:
        raise ValueError(
            f"Bank of England response is not the expected CSV (columns: {reader.fieldnames})"
        )
    rows = []
    for record in reader:
        day, value = (record.get("DATE") or "").strip(), (record.get(SERIES) or "").strip()
        if not day or not value:
            continue
        rows.append(
            {
                "date": datetime.strptime(day, "%d %b %Y").date().isoformat(),
                "rate_pct": float(value),
            }
        )
    return rows


def fetch(session, settings, start: date | None = None) -> list[dict]:
    start = start or date.today() - timedelta(days=DEFAULT_LOOKBACK_DAYS)
    params = {
        "csv.x": "yes",
        "Datefrom": start.strftime("%d/%b/%Y"),
        "Dateto": "now",
        "SeriesCodes": SERIES,
        "CSVF": "TN",
        "UsingCodes": "Y",
        "VPD": "Y",
        "VFD": "N",
    }
    return parse(get(session, URL, params=params).text)
