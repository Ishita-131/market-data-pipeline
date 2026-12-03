import json
from pathlib import Path

import pytest

from pipeline.config import Settings

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


class FakeResponse:
    def __init__(self, body: bytes, url: str, status_code: int = 200):
        self.content = body
        self.text = body.decode("utf-8")
        self.url = url
        self.status_code = status_code

    def json(self):
        return json.loads(self.text)


class FakeSession:
    """Records requests and answers them from a {url_fragment: body} map."""

    def __init__(self, responses: dict[str, bytes]):
        self.responses = responses
        self.calls = []

    def get(self, url, timeout=None, params=None):
        self.calls.append((url, params))
        for fragment, body in self.responses.items():
            if fragment in url:
                return FakeResponse(body, url)
        return FakeResponse(b"not found", url, status_code=404)


@pytest.fixture
def settings():
    return Settings(
        project="test-project",
        dataset="market_data",
        stock_symbols=["LLOY.LON", "BARC.LON"],
        alpha_vantage_api_key="secret-key",
    )
