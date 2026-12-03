import pytest

from pipeline import loader

SCHEMA = [("date", "DATE"), ("currency", "STRING"), ("rate", "FLOAT")]
KEYS = ("date", "currency")


class FakeJob:
    def __init__(self, fail=False, affected=3):
        self.fail, self.num_dml_affected_rows = fail, affected

    def result(self):
        if self.fail:
            raise RuntimeError("merge failed")


class FakeClient:
    def __init__(self, merge_fails=False):
        self.merge_fails = merge_fails
        self.loaded, self.queries, self.deleted = [], [], []

    def load_table_from_json(self, rows, table, job_config):
        self.loaded.append((rows, table, job_config))
        return FakeJob()

    def query(self, sql, job_config=None):
        self.queries.append((sql, job_config))
        return FakeJob(fail=self.merge_fails)

    def delete_table(self, table, not_found_ok=False):
        self.deleted.append(table)


def test_merge_matches_on_keys_and_only_updates_changed_rows():
    sql = loader.merge_sql("p.d.fx_rates", "p.d._staging", SCHEMA, KEYS)
    assert "ON T.date = S.date AND T.currency = S.currency" in sql
    assert "WHEN MATCHED AND (T.rate IS DISTINCT FROM S.rate)" in sql
    assert "INSERT (date, currency, rate, ingested_at)" in sql
    assert "CURRENT_TIMESTAMP()" in sql


def test_load_stages_merges_then_drops_the_staging_table():
    client = FakeClient()
    rows = [{"date": "2026-12-02", "currency": "USD", "rate": 1.08}]
    changed = loader.load(client, "p", "d", "fx_rates", SCHEMA, KEYS, rows)
    staging = client.loaded[0][1]
    assert staging.startswith("p.d._staging_fx_rates_")
    assert "MERGE `p.d.fx_rates`" in client.queries[0][0]
    assert client.deleted == [staging]
    assert changed == 3


def test_staging_table_is_dropped_even_if_the_merge_fails():
    client = FakeClient(merge_fails=True)
    with pytest.raises(RuntimeError):
        loader.load(client, "p", "d", "fx_rates", SCHEMA, KEYS, [{"date": "x"}])
    assert len(client.deleted) == 1


def test_every_bigquery_job_is_labelled_for_cost_attribution():
    client = FakeClient()
    labels = {"pipeline": "market-data", "source": "ecb_fx"}
    loader.load(client, "p", "d", "fx_rates", SCHEMA, KEYS, [{"date": "x"}], labels=labels)
    load_config = client.loaded[0][2]
    merge_config = client.queries[0][1]
    assert load_config.labels == labels
    assert merge_config.labels == labels
