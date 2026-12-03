import json

import pytest

from pipeline import main as cli
from pipeline.sources import REGISTRY


@pytest.fixture
def fake_sources(monkeypatch):
    good = [{"date": "2026-12-02", "currency": "USD", "rate": 1.08}]
    monkeypatch.setattr(REGISTRY["ecb_fx"], "fetch", lambda session, settings, start: good)

    def broken(session, settings, start):
        raise RuntimeError("source is down")

    monkeypatch.setattr(REGISTRY["boe_bank_rate"], "fetch", broken)


def test_dry_run_fetches_and_validates_without_bigquery(fake_sources, capsys):
    code = cli.main(
        ["--source", "ecb_fx", "--dry-run"],
        client_factory=pytest.fail,
        session_factory=lambda: None,
    )
    assert code == 0
    log = json.loads(capsys.readouterr().out.strip())
    assert log["severity"] == "INFO" and log["rows"] == 1


def test_one_failing_source_does_not_stop_the_others(fake_sources, capsys):
    code = cli.main(
        ["--source", "boe_bank_rate", "--source", "ecb_fx", "--dry-run"],
        session_factory=lambda: None,
    )
    lines = [json.loads(line) for line in capsys.readouterr().out.strip().splitlines()]
    assert code == 1
    assert [line["severity"] for line in lines] == ["ERROR", "INFO"]


def test_a_real_run_needs_a_project(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT", raising=False)
    with pytest.raises(SystemExit):
        cli.main(["--source", "ecb_fx"], session_factory=lambda: None)
