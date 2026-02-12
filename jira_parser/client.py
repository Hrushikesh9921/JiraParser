"""Jira REST API client for fetching issue and changelog."""

import os
import re
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

# Load .env from project root (directory containing .env, parent of jira_parser/)
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")


def _strip_env(value: str) -> str:
    """Strip whitespace and optional surrounding single/double quotes from env value."""
    if not value:
        return value
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        value = value[1:-1]
    return value.strip()


# Jira Cloud uses Basic Auth: email + API token (strip quotes if user wrapped token in .env)
JIRA_BASE_URL = _strip_env(os.getenv("JIRA_BASE_URL", "") or "").rstrip("/")
JIRA_EMAIL = _strip_env(os.getenv("JIRA_EMAIL", "") or "")
JIRA_API_TOKEN = _strip_env(os.getenv("JIRA_API_TOKEN", "") or "")

# Field id for status in Jira (changelog items use "status" as field name in most responses)
STATUS_FIELD = "status"


def _auth() -> tuple[str, str]:
    """Return (email, token) for Basic auth."""
    if not JIRA_EMAIL or not JIRA_API_TOKEN:
        raise ValueError(
            "JIRA_EMAIL and JIRA_API_TOKEN must be set in .env (copy from .env.example)"
        )
    return (JIRA_EMAIL, JIRA_API_TOKEN)


def _headers() -> dict[str, str]:
    import base64

    email, token = _auth()
    credentials = base64.b64encode(f"{email}:{token}".encode()).decode()
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Basic {credentials}",
    }


def get_issue_key_from_url(url_or_key: str) -> str:
    """Extract Jira issue key from URL or return as-is if it looks like a key (e.g. DI-69394)."""
    s = url_or_key.strip()
    # Match keys like PROJ-123, DI-69394
    key_pattern = re.compile(r"[A-Z][A-Z0-9]+-\d+", re.IGNORECASE)
    # If it's a URL, try to get key from path /browse/KEY
    if "atlassian.net" in s or "jira" in s.lower():
        m = re.search(r"/browse/([A-Za-z0-9]+-\d+)", s)
        if m:
            return m.group(1).upper()
        # Last resort: find key pattern anywhere
        found = key_pattern.search(s)
        if found:
            return found.group(0).upper()
    # Already a key
    found = key_pattern.match(s) or key_pattern.search(s)
    if found:
        return found.group(0).upper()
    return s


def fetch_issue(issue_key: str) -> dict[str, Any] | None:
    """Fetch issue details (key, summary, status) via GET /rest/api/3/issue/{key}."""
    if not JIRA_BASE_URL:
        raise ValueError("JIRA_BASE_URL must be set in .env")
    url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}"
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(url, headers=_headers())
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


def fetch_changelog(issue_key: str) -> list[dict[str, Any]]:
    """Fetch full changelog for an issue (all pages). Returns list of history entries."""
    if not JIRA_BASE_URL:
        raise ValueError("JIRA_BASE_URL must be set in .env")
    base_url = f"{JIRA_BASE_URL}/rest/api/3/issue/{issue_key}/changelog"
    all_histories: list[dict[str, Any]] = []
    start_at = 0
    max_results = 100
    with httpx.Client(timeout=30.0) as client:
        while True:
            url = f"{base_url}?startAt={start_at}&maxResults={max_results}"
            resp = client.get(url, headers=_headers())
            if resp.status_code == 404:
                return []
            resp.raise_for_status()
            data = resp.json()
            values = data.get("values") or []
            all_histories.extend(values)
            if data.get("isLast", True) or not values:
                break
            start_at = data.get("startAt", 0) + len(values)
            if start_at >= data.get("total", 0):
                break
    return all_histories
