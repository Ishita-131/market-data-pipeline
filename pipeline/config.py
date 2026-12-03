"""Runtime settings, read from environment variables."""

import os
from dataclasses import dataclass, field

DEFAULT_STOCK_SYMBOLS = "LLOY.LON,BARC.LON,HSBA.LON,NWG.LON"


@dataclass(frozen=True)
class Settings:
    project: str
    dataset: str
    stock_symbols: list[str] = field(default_factory=list)
    alpha_vantage_api_key: str | None = None


def load_settings() -> Settings:
    symbols = os.environ.get("STOCK_SYMBOLS", DEFAULT_STOCK_SYMBOLS)
    return Settings(
        project=os.environ.get("GCP_PROJECT", ""),
        dataset=os.environ.get("BQ_DATASET", "market_data"),
        stock_symbols=[s.strip() for s in symbols.split(",") if s.strip()],
        alpha_vantage_api_key=os.environ.get("ALPHA_VANTAGE_API_KEY") or None,
    )
