"""Command-line entry point.

    python -m pipeline.main --source ecb_fx
    python -m pipeline.main --source boe_bank_rate --source ons_inflation
    python -m pipeline.main --source ecb_fx --start 2024-01-01   # backfill
    python -m pipeline.main --source ecb_fx --dry-run            # fetch and check only

Logs are JSON lines, which Cloud Logging turns into structured entries.
"""

import argparse
import json
import sys
import time
from datetime import date

from pipeline import loader, sources
from pipeline.config import load_settings
from pipeline.http import make_session
from pipeline.quality import validate


def log(severity: str, message: str, **fields) -> None:
    print(json.dumps({"severity": severity, "message": message, **fields}), flush=True)


def run_source(name, settings, session, client, start, dry_run) -> int:
    source = sources.REGISTRY[name]
    started = time.monotonic()
    rows = source.fetch(session, settings, start)
    validate(source.TABLE, rows, source.KEYS)
    if dry_run:
        log(
            "INFO",
            f"{name}: fetched {len(rows)} valid rows (dry run, nothing written)",
            source=name,
            rows=len(rows),
        )
        return 0
    changed = loader.load(
        client,
        settings.project,
        settings.dataset,
        source.TABLE,
        source.SCHEMA,
        source.KEYS,
        rows,
        labels={"pipeline": "market-data", "source": name},
    )
    log(
        "INFO",
        f"{name}: fetched {len(rows)} rows, {changed} inserted or updated",
        source=name,
        rows=len(rows),
        changed=changed,
        seconds=round(time.monotonic() - started, 1),
    )
    return changed


def make_client(project: str):
    from google.cloud import bigquery

    return bigquery.Client(project=project)


def main(argv=None, client_factory=make_client, session_factory=make_session) -> int:
    parser = argparse.ArgumentParser(description="Load public financial data into BigQuery.")
    parser.add_argument(
        "--source",
        action="append",
        required=True,
        choices=sorted(sources.REGISTRY),
        help="Source to load (repeatable)",
    )
    parser.add_argument(
        "--start", type=date.fromisoformat, help="Backfill from this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Fetch and validate without writing to BigQuery"
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    if not args.dry_run and not settings.project:
        parser.error("set the GCP_PROJECT environment variable, or use --dry-run")

    session = session_factory()
    client = None if args.dry_run else client_factory(settings.project)

    failures = []
    for name in args.source:
        try:
            run_source(name, settings, session, client, args.start, args.dry_run)
        except Exception as exc:  # one bad source must not stop the others
            log("ERROR", f"{name} failed: {exc}", source=name, error=type(exc).__name__)
            failures.append(name)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
