# Jira Ticket Activity Parser (MCP)

Python utility that parses a Jira ticket’s **activity**: how it moved from one status to another and **how long it spent in each status** (e.g. To Do → In Progress, QA → Done). Exposed as an **MCP server** via [FastMCP](https://gofastmcp.com/) so any MCP client (Cursor, Claude Desktop, etc.) can use it.

## Features

- **Status transition history** – Full path: e.g. To Do → In Progress → Code Review → QA → Done, with timestamps and author.
- **Time in each status** – Duration in each status (e.g. "2d 3h" in QA, "1d" in In Progress).
- **Flexible input** – Accepts issue key (`DI-69394`) or full URL (`https://deepintent.atlassian.net/browse/DI-69394`).
- **MCP tools** – Use from Cursor, Claude Desktop, or any MCP client.

## Setup

### 1. Install dependencies

```bash
cd JiraParser
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Jira credentials

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
JIRA_BASE_URL=https://deepintent.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your-api-token
```

- **JIRA_BASE_URL**: Your Jira Cloud base URL (no trailing slash).
- **JIRA_EMAIL**: Your Atlassian account email.
- **JIRA_API_TOKEN**: Create at [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens). Do not use your account password.

## Running the MCP server

### Stdio (default, for Cursor / Claude Desktop)

```bash
python server.py
```

Or with the FastMCP CLI:

```bash
fastmcp run server.py:mcp
```

### HTTP (for remote or web clients)

```bash
fastmcp run server.py:mcp --transport http --port 8000
```

Then connect to `http://localhost:8000/mcp`.

## MCP tools

| Tool | Description |
|------|-------------|
| `get_ticket_activity_report` | Full activity: transitions + time in each status. |
| `get_status_transitions` | Only status transition history (from → to, time, author). |
| `get_time_in_each_status` | Only time spent in each status (duration per status). |
| `extract_issue_key` | Get issue key from a Jira URL or key string. |

## Using in Cursor

1. Open **Cursor Settings → MCP** (or edit `~/.cursor/mcp.json`).
2. Add the Jira Parser server, for example:

**Stdio:**

```json
{
  "mcpServers": {
    "jira-parser": {
      "command": "/path/to/JiraParser/.venv/bin/python",
      "args": ["/path/to/JiraParser/server.py"]
    }
  }
}
```

Or using the project venv (run from project root):

```json
{
  "mcpServers": {
    "jira-parser": {
      "command": "python",
      "args": ["/path/to/JiraParser/server.py"],
      "cwd": "/path/to/JiraParser",
      "env": {
        "JIRA_BASE_URL": "https://your-domain.atlassian.net",
        "JIRA_EMAIL": "your-email@example.com",
        "JIRA_API_TOKEN": "<your-token>"
      }
    }
  }
}
```

Replace `/path/to/JiraParser` with your actual project path.

(You can omit `env` if you use a `.env` file in the project directory.)

3. Restart Cursor or reload MCP; the tools will appear for the AI to call.

## Using the parser in Python (no MCP)

```python
from jira_parser import get_ticket_activity

activity = get_ticket_activity("DI-69394")
# or
activity = get_ticket_activity("https://deepintent.atlassian.net/browse/DI-69394")

print(activity.issue_key, activity.current_status)
for t in activity.transitions:
    print(f"  {t.from_status} → {t.to_status} at {t.at}")
for t in activity.time_in_status:
    print(f"  {t.status}: {t.duration_human}")
```

Run from the project root so that `jira_parser` is importable.

## QA report (CSV batch)

Generate a report of time-in-QA and p50/p90 categorization for a list of tickets.

### Steps to run the QA report

1. **Ensure credentials are set**  
   Make sure `.env` has `JIRA_BASE_URL`, `JIRA_EMAIL`, and `JIRA_API_TOKEN` (see [Setup](#setup)).

2. **Update the ticket list**  
   Edit `ticket_list.csv` and add one Jira ticket per row under the `ticket` column. You can use either:
   - Full URL: `https://deepintent.atlassian.net/browse/DI-89185`
   - Or issue key: `DI-89185`  
   Include a header row with column name `ticket`.

3. **Run the report**  
   From the project root:
   ```bash
   cd JiraParser
   python qa_report.py
   ```

4. **Open the result**  
   Output is written to `result.csv` in the same directory. Columns:
   - **ticket_id** – Jira issue key  
   - **ticket_type** – Issue type from Jira (e.g. Bug, Story, Sub-task)  
   - **time_to_qa** – Total time in QA status (e.g. `2d 1h 14m`). For **Sub-tasks**, this is the **parent story’s** time in QA.  
   - **p50** – `Yes` if time in QA &lt; 4 days, else `No`  
   - **p90** – `Yes` if time in QA ≥ 4 days, else `No`  

   **Sub-tasks:** When the ticket type is Sub-task, time_in_qa and p50/p90 are taken from the **parent story** and recorded against the sub-task row.  

To rerun after changing the ticket list, repeat **steps 2 and 3**: update `ticket_list.csv`, then run `python qa_report.py` again.

### Optional: verify credentials first

```bash
python check_credentials.py
```

## API

- **Jira REST API v3**: [Get issue](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/#api-rest-api-3-issue-issueidorkey-get), [Get changelog](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/#api-rest-api-3-issue-issueidorkey-changelog-get).
- Changelog is paginated; the client fetches all pages and filters `field == "status"` to build transitions and time-in-status.

## License

MIT.
