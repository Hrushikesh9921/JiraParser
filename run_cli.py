#!/usr/bin/env python3
"""
CLI to test the Jira parser without MCP. Usage:
  python run_cli.py DI-69394
  python run_cli.py "https://deepintent.atlassian.net/browse/DI-69394"
"""

import json
import sys

from jira_parser import get_ticket_activity


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python run_cli.py <issue_key_or_url>", file=sys.stderr)
        sys.exit(1)
    key_or_url = sys.argv[1]
    try:
        activity = get_ticket_activity(key_or_url)
        out = activity.to_dict()
        if not activity.transitions and activity.current_status is None:
            print(
                "Note: No issue data or changelog. The ticket may not exist or this account may not have permission to see it.",
                file=sys.stderr,
            )
        print(json.dumps(out, indent=2))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
