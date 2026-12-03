"""Idempotent loads into BigQuery.

Each batch is loaded into a temporary staging table, then MERGEd into the
target table on its key columns. Re-running a job (or backfilling a range that
overlaps existing data) therefore never creates duplicates, and a row's
ingested_at only changes when its values actually change.

Every BigQuery job carries labels (pipeline and source), so the pipeline_costs
view can attribute BigQuery usage and cost to each data source.
"""

import uuid

from google.cloud import bigquery


def merge_sql(
    target: str, staging: str, schema: list[tuple[str, str]], keys: tuple[str, ...]
) -> str:
    columns = [name for name, _ in schema]
    values = [c for c in columns if c not in keys]
    on = " AND ".join(f"T.{k} = S.{k}" for k in keys)
    changed = " OR ".join(f"T.{c} IS DISTINCT FROM S.{c}" for c in values)
    updates = ", ".join(f"{c} = S.{c}" for c in values)
    insert_columns = ", ".join([*columns, "ingested_at"])
    insert_values = ", ".join([*(f"S.{c}" for c in columns), "CURRENT_TIMESTAMP()"])
    return (
        f"MERGE `{target}` T\n"
        f"USING `{staging}` S\n"
        f"ON {on}\n"
        f"WHEN MATCHED AND ({changed}) THEN\n"
        f"  UPDATE SET {updates}, ingested_at = CURRENT_TIMESTAMP()\n"
        f"WHEN NOT MATCHED THEN\n"
        f"  INSERT ({insert_columns}) VALUES ({insert_values})"
    )


def load(
    client: bigquery.Client,
    project: str,
    dataset: str,
    table: str,
    schema: list[tuple[str, str]],
    keys: tuple[str, ...],
    rows: list[dict],
    labels: dict[str, str] | None = None,
) -> int:
    """Upsert rows into project.dataset.table. Returns the number of rows inserted or changed."""
    target = f"{project}.{dataset}.{table}"
    staging = f"{project}.{dataset}._staging_{table}_{uuid.uuid4().hex[:8]}"
    job_config = bigquery.LoadJobConfig(
        schema=[bigquery.SchemaField(name, field_type) for name, field_type in schema],
        write_disposition="WRITE_TRUNCATE",
        labels=labels or {},
    )
    client.load_table_from_json(rows, staging, job_config=job_config).result()
    try:
        merge = client.query(
            merge_sql(target, staging, schema, keys),
            job_config=bigquery.QueryJobConfig(labels=labels or {}),
        )
        merge.result()
        return merge.num_dml_affected_rows or 0
    finally:
        client.delete_table(staging, not_found_ok=True)
