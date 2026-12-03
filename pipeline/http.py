"""Shared HTTP session: retries with back-off and a descriptive User-Agent."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "market-data-pipeline/1.0 (+https://github.com/Ishita-131/market-data-pipeline)"
TIMEOUT_SECONDS = 30


def make_session() -> requests.Session:
    retry = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = USER_AGENT
    return session


def get(session: requests.Session, url: str, **kwargs) -> requests.Response:
    """GET a URL and raise on HTTP errors without echoing the query string.

    Query strings can contain API keys, so errors only name the host and path.
    """
    response = session.get(url, timeout=TIMEOUT_SECONDS, **kwargs)
    if response.status_code >= 400:
        raise requests.HTTPError(
            f"HTTP {response.status_code} from {response.url.split('?')[0]}"
        ) from None
    return response
