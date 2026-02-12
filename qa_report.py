#!/usr/bin/env python3
"""
Generate QA report from a CSV of Jira ticket URLs.

Reads ticket_list.csv, computes time-in-QA per ticket, and categorizes:
- p50: time in QA < 4 days
- p90: time in QA >= 4 days

Output: result.csv with columns ticket_id, time_to_qa, p50, p90.
"""

import csv
import sys
from pathlib import Path

# Add project root so jira_parser is importable
sys.path.insert(0, str(Path(__file__).resolve().parent))

from jira_parser import get_ticket_activity, parse_issue_key

DAYS_THRESHOLD = 4  # < 4 days = p50, >= 4 days = p90
SECONDS_PER_DAY = 86400


def _duration_human(seconds: float) -> str:
    if seconds < 0:
        return "0s"
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if not parts:
        parts.append(f"{int(seconds)}s")
    return " ".join(parts)


def get_time_in_qa_seconds(activity) -> float | None:
    """Total time (seconds) the ticket spent in QA status. None if never in QA."""
    total = 0.0
    for t in activity.time_in_status:
        if t.status.strip().lower() == "qa":
            total += t.duration_seconds
    return total if total > 0 else None


def main() -> None:
    input_path = Path(__file__).parent / "ticket_list.csv"
    output_path = Path(__file__).parent / "result.csv"

    if not input_path.exists():
        print(f"Error: {input_path} not found", file=sys.stderr)
        sys.exit(1)

    # Read ticket list (header: ticket; column may be "ticket" or first column)
    with open(input_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    if not rows:
        print("No rows in ticket_list.csv", file=sys.stderr)
        sys.exit(1)
    # Support "ticket" or first column as URL/key
    header = list(rows[0].keys())
    ticket_col = "ticket" if "ticket" in header else header[0]
    all_rows = [row[ticket_col].strip() for row in rows if row.get(ticket_col, "").strip()]
    ticket_urls = [r for r in all_rows if not r.startswith("#")]

    results = []
    ticket_idx = 0
    for row_value in all_rows:
        if row_value.startswith("#"):
            results.append({
                "ticket_id": row_value,
                "ticket_type": "",
                "time_to_qa": "",
                "p50": "",
                "p90": "",
            })
            continue
        ticket_idx += 1
        ticket_id = parse_issue_key(row_value)
        print(f"[{ticket_idx}/{len(ticket_urls)}] {ticket_id}...", flush=True)
        try:
            activity = get_ticket_activity(row_value)
        except Exception as e:
            print(f"  Error: {e}", file=sys.stderr)
            results.append({
                "ticket_id": ticket_id,
                "ticket_type": "N/A",
                "time_to_qa": "N/A",
                "p50": "N/A",
                "p90": "N/A",
            })
            continue
        ticket_type = activity.issue_type or "N/A"
        # For Sub-tasks, use parent story's QA timings
        activity_for_qa = activity
        if (ticket_type or "").strip().lower() in ("sub-task", "subtask") and activity.parent_issue_key:
            try:
                parent_activity = get_ticket_activity(activity.parent_issue_key)
                activity_for_qa = parent_activity
            except Exception as e:
                print(f"  Warning: could not fetch parent {activity.parent_issue_key}: {e}", file=sys.stderr)
        qa_seconds = get_time_in_qa_seconds(activity_for_qa)
        if qa_seconds is None:
            time_to_qa = "N/A"
            p50_val = "N/A"
            p90_val = "N/A"
        else:
            time_to_qa = _duration_human(qa_seconds)
            qa_days = qa_seconds / SECONDS_PER_DAY
            p50_val = 1 if qa_days < DAYS_THRESHOLD else 0
            p90_val = 1 if qa_days >= DAYS_THRESHOLD else 0
        results.append({
            "ticket_id": ticket_id,
            "ticket_type": ticket_type,
            "time_to_qa": time_to_qa,
            "p50": p50_val,
            "p90": p90_val,
        })

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["ticket_id", "ticket_type", "time_to_qa", "p50", "p90"]
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"Wrote {len(results)} rows to {output_path}")


if __name__ == "__main__":
    main()
