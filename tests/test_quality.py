import pytest

from pipeline.quality import DataQualityError, validate

KEYS = ("date", "currency")


def row(day="2026-12-02", currency="USD", rate=1.08):
    return {"date": day, "currency": currency, "rate": rate}


def test_valid_rows_pass():
    validate("fx_rates", [row(), row(currency="GBP", rate=0.83)], KEYS)


@pytest.mark.parametrize(
    "rows, message",
    [
        ([], "no rows"),
        ([row(), row()], "duplicate"),
        ([row(currency=None)], "missing a key"),
        ([row(rate=-1)], "outside"),
        ([row(rate=None)], "outside"),
    ],
)
def test_bad_batches_are_rejected(rows, message):
    with pytest.raises(DataQualityError, match=message):
        validate("fx_rates", rows, KEYS)
