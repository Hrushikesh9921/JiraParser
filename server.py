"""
Jira Ticket Activity MCP Server.

Exposes tools to parse Jira ticket activity (status transitions and time in each status).
Use with any MCP client (Cursor, Claude Desktop, etc.) via stdio or HTTP.
"""

from __future__ import annotations

from fastmcp import FastMCP

from jira_parser.parser import get_ticket_activity, parse_issue_key

mcp = FastMCP(
    name="Jira Parser",
    description="Parse Jira ticket activity: status transitions and time spent in each status (e.g. To Do → In Progress, QA → Done).",
)


@mcp.tool(
    description="Get the full activity for a Jira ticket: how it moved from one status to another and how long it spent in each status (e.g. time in QA, To Do, In Progress, Done). Provide the issue key (e.g. DI-69394) or the full Jira URL."
)
def get_ticket_activity_report(issue_key_or_url: str) -> dict:
    """
    Fetch and parse a Jira ticket's activity. Returns status transition history
    and time spent in each status.
    """
    activity = get_ticket_activity(issue_key_or_url)
    return activity.to_dict()


@mcp.tool(
    description="Get only the status transition history for a Jira ticket: each move from one status to another with timestamp and author. Provide issue key (e.g. DI-69394) or full Jira URL."
)
def get_status_transitions(issue_key_or_url: str) -> dict:
    """Return the list of status transitions (from_status → to_status, at, author)."""
    activity = get_ticket_activity(issue_key_or_url)
    return {
        "issue_key": activity.issue_key,
        "summary": activity.summary,
        "current_status": activity.current_status,
        "transitions": [t.to_dict() for t in activity.transitions],
    }


@mcp.tool(
    description="Get the time spent in each status for a Jira ticket (e.g. 2d in QA, 1d in In Progress). Provide issue key (e.g. DI-69394) or full Jira URL."
)
def get_time_in_each_status(issue_key_or_url: str) -> dict:
    """Return time spent in each status with human-readable duration."""
    activity = get_ticket_activity(issue_key_or_url)
    return {
        "issue_key": activity.issue_key,
        "summary": activity.summary,
        "current_status": activity.current_status,
        "time_in_status": [t.to_dict() for t in activity.time_in_status],
    }


@mcp.tool(
    description="Extract the Jira issue key from a URL or return the key if already provided. E.g. https://deepintent.atlassian.net/browse/DI-69394 → DI-69394."
)
def extract_issue_key(issue_key_or_url: str) -> dict:
    """Return the canonical issue key (e.g. DI-69394)."""
    key = parse_issue_key(issue_key_or_url)
    return {"issue_key": key, "input": issue_key_or_url}


if __name__ == "__main__":
    mcp.run()
