"""Shared HTTP session: polite User-Agent, timeouts, and retries with backoff."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_TIMEOUT = 20


def session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=4,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = "data-apps/0.1 (personal sports dashboard)"
    return s


def get_json(s: requests.Session, url: str, **params) -> dict:
    r = s.get(url, params=params or None, timeout=DEFAULT_TIMEOUT)
    r.raise_for_status()
    return r.json()
