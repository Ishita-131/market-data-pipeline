"""Checks that run on every batch before anything is written to BigQuery."""

# table -> (column to range-check, lowest plausible value, highest plausible value)
RANGE_CHECKS = {
    "fx_rates": ("rate", 0.0001, 100_000),
    "uk_bank_rate": ("rate_pct", -5, 25),
    "uk_inflation": ("annual_rate_pct", -20, 50),
    "stock_prices": ("close", 0.0001, 10_000_000),
}


class DataQualityError(ValueError):
    """A batch failed validation, so nothing was loaded."""


def validate(table: str, rows: list[dict], keys: tuple[str, ...]) -> None:
    if not rows:
        raise DataQualityError(f"{table}: the source returned no rows")

    seen = set()
    for row in rows:
        key = tuple(row.get(k) for k in keys)
        if any(part in (None, "") for part in key):
            raise DataQualityError(f"{table}: row is missing a key column: {row}")
        if key in seen:
            duplicate = dict(zip(keys, key, strict=True))
            raise DataQualityError(f"{table}: duplicate row for {duplicate}")
        seen.add(key)

    column, low, high = RANGE_CHECKS[table]
    out_of_range = [r for r in rows if r.get(column) is None or not low <= r[column] <= high]
    if out_of_range:
        raise DataQualityError(
            f"{table}: {len(out_of_range)} rows have {column} outside {low} to {high}, "
            f"for example {out_of_range[0]}"
        )
