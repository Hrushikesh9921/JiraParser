"""Parse Jira changelog into status transitions and time spent per status."""

from datetime import datetime, timezone

from jira_parser.client import fetch_changelog, fetch_issue, get_issue_key_from_url
from jira_parser.models import StatusTransition, TimeInStatus, TicketActivity


def parse_issue_key(url_or_key: str) -> str:
    """Extract Jira issue key from a URL or key string."""
    return get_issue_key_from_url(url_or_key)


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        # Jira often returns ISO format with timezone
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


def _duration_human(seconds: float) -> str:
    if seconds < 0:
        return "0s"
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)


def _extract_status_transitions(changelog_histories: list[dict]) -> list[StatusTransition]:
    """From changelog histories, extract status field changes in chronological order."""
    transitions: list[StatusTransition] = []
    for hist in changelog_histories:
        created = hist.get("created")
        if not created:
            continue
        at = _parse_iso(created)
        if not at:
            continue
        author = hist.get("author") or {}
        display_name = author.get("displayName") if isinstance(author, dict) else None
        account_id = author.get("accountId") if isinstance(author, dict) else None
        for item in hist.get("items") or []:
            if item.get("field") != "status":
                continue
            from_str = item.get("fromString") or ""
            to_str = item.get("toString") or ""
            transitions.append(
                StatusTransition(
                    from_status=from_str,
                    to_status=to_str,
                    at=at,
                    author_display_name=display_name,
                    author_account_id=account_id,
                )
            )
    transitions.sort(key=lambda t: t.at)
    return transitions


def _compute_time_in_status(
    transitions: list[StatusTransition], current_status: str | None, now: datetime
) -> list[TimeInStatus]:
    """Compute time spent in each status from transition list."""
    if not transitions:
        return []
    result: list[TimeInStatus] = []
    for i, t in enumerate(transitions):
        # Time in status = from (when we entered) to (when we left)
        entered_at = t.at
        if i + 1 < len(transitions):
            left_at = transitions[i + 1].at
        else:
            left_at = now if current_status else None
        status = t.to_status
        end = left_at if left_at else now
        duration_seconds = (end - entered_at).total_seconds()
        result.append(
            TimeInStatus(
                status=status,
                entered_at=entered_at,
                left_at=left_at,
                duration_seconds=duration_seconds,
                duration_human=_duration_human(duration_seconds),
            )
        )
    return result


def get_ticket_activity(issue_key_or_url: str) -> TicketActivity:
    """
    Fetch a Jira ticket's full activity: status transition history and time in each status.

    Args:
        issue_key_or_url: Jira issue key (e.g. DI-69394) or full URL
            (e.g. https://deepintent.atlassian.net/browse/DI-69394)

    Returns:
        TicketActivity with transitions and time_in_status.
    """
    issue_key = parse_issue_key(issue_key_or_url)
    issue = fetch_issue(issue_key)
    changelog = fetch_changelog(issue_key)

    summary = None
    current_status = None
    issue_type = None
    parent_issue_key = None
    if issue:
        fields = issue.get("fields") or {}
        summary = fields.get("summary")
        status_obj = fields.get("status")
        if isinstance(status_obj, dict):
            current_status = status_obj.get("name")
        type_obj = fields.get("issuetype")
        if isinstance(type_obj, dict):
            issue_type = type_obj.get("name")  # e.g. Bug, Story, Sub-task
        parent_obj = fields.get("parent")
        if isinstance(parent_obj, dict) and parent_obj.get("key"):
            parent_issue_key = parent_obj.get("key")

    histories = changelog
    transitions = _extract_status_transitions(histories)
    now = datetime.now(timezone.utc)
    time_in_status = _compute_time_in_status(transitions, current_status, now)

    return TicketActivity(
        issue_key=issue_key,
        summary=summary,
        current_status=current_status,
        issue_type=issue_type,
        parent_issue_key=parent_issue_key,
        transitions=transitions,
        time_in_status=time_in_status,
    )
