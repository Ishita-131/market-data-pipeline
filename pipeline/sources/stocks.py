"""Daily share prices from Alpha Vantage (TIME_SERIES_DAILY).

The free API tier returns the latest 100 trading days per request and allows
25 requests a day, so the job pauses between symbols. London-listed prices are
quoted in pence (GBX).
"""

import time
from datetime import date

from pipeline.http import get

NAME = "stock_prices"
TABLE = "stock_prices"
KEYS = ("date", "symbol")
SCHEMA = [
    ("date", "DATE"),
    ("symbol", "STRING"),
    ("open", "FLOAT"),
    ("high", "FLOAT"),
    ("low", "FLOAT"),
    ("close", "FLOAT"),
    ("volume", "INTEGER"),
]

URL = "https://www.alphavantage.co/query"
PAUSE_SECONDS = 15


class AlphaVantageError(RuntimeError):
    """Alpha Vantage answered with an error, a rate-limit notice or no data."""


def parse(payload: dict, symbol: str, start: date | None = None) -> list[dict]:
    for key in ("Error Message", "Note", "Information"):
        if key in payload:
            raise AlphaVantageError(f"{symbol}: {payload[key]}")
    series = payload.get("Time Series (Daily)")
    if not series:
        raise AlphaVantageError(f"{symbol}: no daily prices in the response")
    rows = []
    for day, bar in series.items():
        if start and date.fromisoformat(day) < start:
            continue
        rows.append(
            {
                "date": day,
                "symbol": symbol,
                "open": float(bar["1. open"]),
                "high": float(bar["2. high"]),
                "low": float(bar["3. low"]),
                "close": float(bar["4. close"]),
                "volume": int(float(bar["5. volume"])),
            }
        )
    return rows


def fetch(session, settings, start: date | None = None, sleep=time.sleep) -> list[dict]:
    if not settings.alpha_vantage_api_key:
        raise AlphaVantageError("ALPHA_VANTAGE_API_KEY is not set")
    rows = []
    for i, symbol in enumerate(settings.stock_symbols):
        if i:
            sleep(PAUSE_SECONDS)
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "outputsize": "compact",
            "apikey": settings.alpha_vantage_api_key,
        }
        rows += parse(get(session, URL, params=params).json(), symbol, start)
    return rows
