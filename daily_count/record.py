"""UVR6's anonymous daily count, written down once a day.

Each installed UVR6 (v6.0.3 and later) fetches one tiny file of the daily-count release of this
repository once a day (uvr6/daily_count.py in UVR6). GitHub counts the downloads of every release
file. This script reads those totals and writes down how much each one grew since the last run:
that growth is the number of copies of UVR6 opened that day. Nothing else is collected anywhere.

Run by .github/workflows/daily_count.yml shortly after midnight UTC. Writes history.csv (every day)
and README.md (the last 30 days, with a chart) beside itself. Standard library only."""

from __future__ import annotations

import csv
import datetime
import json
import os
import sys
import urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "Anjok07/uvr6_application_data")
TAG = "daily-count"
PLATFORMS = ("windows", "mac", "linux")
HERE = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(HERE, "history.csv")
SUMMARY = os.path.join(HERE, "README.md")
FIELDS = ["date", "days", "windows", "mac", "linux", "total"] + [f"{p}_downloads" for p in PLATFORMS]
SHOWN_DAYS = 30


def fetch_release(repo: str = REPO, token: str | None = None) -> dict:
    request = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/tags/{TAG}",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "uvr6-daily-count"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def totals(release: dict) -> dict[str, int]:
    """The download total of each platform's file. A file that is not on the release counts 0."""
    out = {p: 0 for p in PLATFORMS}
    for asset in release.get("assets") or []:
        for p in PLATFORMS:
            if asset.get("name") == f"daily_{p}.txt":
                out[p] = int(asset.get("download_count") or 0)
    return out


def read_history(path: str = HISTORY) -> list[dict]:
    if not os.path.isfile(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def add_day(rows: list[dict], date: datetime.date, now: dict[str, int]) -> list[dict]:
    """The row for ``date``: each platform's growth since the last row. The first row has no growth
    to show (only the totals it starts from). A day the job did not run is covered by the next row,
    whose "days" says how many days its numbers cover. A second run for the same date replaces it."""
    rows = [r for r in rows if r["date"] != date.isoformat()]
    last = rows[-1] if rows else None
    row = {"date": date.isoformat()}
    for p in PLATFORMS:
        row[f"{p}_downloads"] = str(now[p])
    if last is None:
        row.update({"days": "", **{p: "" for p in PLATFORMS}, "total": ""})
    else:
        days = (date - datetime.date.fromisoformat(last["date"])).days
        grown = {p: max(0, now[p] - int(last.get(f"{p}_downloads") or 0)) for p in PLATFORMS}
        row.update({"days": str(days), **{p: str(grown[p]) for p in PLATFORMS}, "total": str(sum(grown.values()))})
    rows.append(row)
    rows.sort(key=lambda r: r["date"])
    return rows


def write_history(rows: list[dict], path: str = HISTORY) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in FIELDS})


def summary(rows: list[dict]) -> str:
    counted = [r for r in rows if r.get("total")]
    lines = ["# UVR6 anonymous daily count", "",
             "How many copies of UVR6 were opened each day (UTC). Each copy counts once a day at most.", "",
             "It's anonymous. Once a day, each copy fetches one tiny file of the "
             f"[daily-count release](https://github.com/{REPO}/releases/tag/{TAG}), the same kind of request UVR6 makes "
             "to check for updates, and GitHub counts the downloads. No ID and nothing about the person or their computer "
             "is sent, so the count can't tell one copy from another or follow a copy from day to day. "
             "Copies that are offline, or have the count turned off in the Settings Guide, aren't counted.", ""]
    if not counted:
        lines += ["The first day is counted after the second run of the job.", ""]
        return "\n".join(lines)
    shown = counted[-SHOWN_DAYS:]
    one_day = [r for r in shown if r.get("days") == "1"]
    if one_day:
        week = one_day[-7:]
        lines += [f"**Last day:** {int(one_day[-1]['total']):,}  ",
                  f"**Average of the last {len(week)} days:** {round(sum(int(r['total']) for r in week) / len(week)):,}", ""]
        lines += ["```mermaid", "xychart-beta", '    title "Copies of UVR6 opened per day"',
                  "    x-axis [" + ", ".join(f'"{r["date"][5:]}"' for r in one_day) + "]",
                  '    y-axis "Copies"',
                  "    line [" + ", ".join(r["total"] for r in one_day) + "]", "```", ""]
    lines += ["| Day (UTC) | Windows | Mac | Linux | All |", "|---|---:|---:|---:|---:|"]
    for r in reversed(shown):
        note = "" if r.get("days") == "1" else f" ({r['days']} days)"
        lines.append(f"| {r['date']}{note} | {int(r['windows']):,} | {int(r['mac']):,} | {int(r['linux']):,} | {int(r['total']):,} |")
    lines += ["", "Every day since the start is in [history.csv](history.csv)."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, release: dict | None = None, today: datetime.date | None = None) -> int:
    """Run shortly after midnight UTC: the downloads up to now belong to the day that just ended."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    if release is None:
        release = fetch_release(token=os.environ.get("GITHUB_TOKEN"))
    rows = add_day(read_history(), today - datetime.timedelta(days=1), totals(release))
    write_history(rows)
    with open(SUMMARY, "w", encoding="utf-8", newline="\n") as f:
        f.write(summary(rows))
    last = rows[-1]
    print(f"{last['date']}: {last['total'] or 'starting point'} ({', '.join(f'{p} {last[p] or 0}' for p in PLATFORMS)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
