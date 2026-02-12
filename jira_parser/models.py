"""Data models for Jira ticket activity."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class StatusTransition:
    """A single status change: from_status -> to_status at a given time."""

    from_status: str
    to_status: str
    at: datetime
    author_display_name: str | None = None
    author_account_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_status": self.from_status,
            "to_status": self.to_status,
            "at": self.at.isoformat(),
            "author_display_name": self.author_display_name,
            "author_account_id": self.author_account_id,
        }


@dataclass
class TimeInStatus:
    """Time spent in a single status (from enter to exit or now)."""

    status: str
    entered_at: datetime
    left_at: datetime | None  # None = still in this status (current)
    duration_seconds: float
    duration_human: str  # e.g. "2d 3h 15m"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "entered_at": self.entered_at.isoformat(),
            "left_at": self.left_at.isoformat() if self.left_at else None,
            "duration_seconds": self.duration_seconds,
            "duration_human": self.duration_human,
        }


@dataclass
class TicketActivity:
    """Full activity for a Jira ticket: transitions and time per status."""

    issue_key: str
    summary: str | None
    current_status: str | None
    issue_type: str | None  # e.g. Bug, Story, Sub-task
    parent_issue_key: str | None  # Set for Sub-tasks; parent story key
    transitions: list[StatusTransition]
    time_in_status: list[TimeInStatus]

    def to_dict(self) -> dict[str, Any]:
        return {
            "issue_key": self.issue_key,
            "summary": self.summary,
            "current_status": self.current_status,
            "issue_type": self.issue_type,
            "parent_issue_key": self.parent_issue_key,
            "transitions": [t.to_dict() for t in self.transitions],
            "time_in_status": [t.to_dict() for t in self.time_in_status],
        }
