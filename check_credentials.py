#!/usr/bin/env python3
"""
Verify Jira credentials in .env. Run: python check_credentials.py

- 200: Token is valid; you're logged in as the shown user.
- 401: Token is invalid, expired, or wrong (create a new token at https://id.atlassian.com/manage-profile/security/api-tokens).
"""

import sys
from jira_parser.client import JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, _headers

def main():
    if not JIRA_BASE_URL:
        print("Error: JIRA_BASE_URL not set in .env", file=sys.stderr)
        sys.exit(1)
    if not JIRA_EMAIL or not JIRA_API_TOKEN:
        print("Error: JIRA_EMAIL and JIRA_API_TOKEN must be set in .env", file=sys.stderr)
        sys.exit(1)
    import httpx
    r = httpx.get(f"{JIRA_BASE_URL}/rest/api/3/myself", headers=_headers(), timeout=15)
    if r.status_code == 200:
        d = r.json()
        print("Credentials OK. Logged in as:", d.get("displayName"), "|", d.get("emailAddress"))
        return
    if r.status_code == 401:
        print("Token invalid or expired (401). Create a new API token at:", file=sys.stderr)
        print("  https://id.atlassian.com/manage-profile/security/api-tokens", file=sys.stderr)
        print("Use your Atlassian account email and the new token in .env (no quotes needed).", file=sys.stderr)
        sys.exit(1)
    print("Unexpected response:", r.status_code, r.text[:200], file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
