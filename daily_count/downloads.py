"""UVR's downloads, written down once a day.

GitHub only keeps a running total for every release file. This script reads the totals of UVR's
releases and writes down how much each one grew since the last run: that growth is the day's
downloads. Run after record.py by .github/workflows/daily_count.yml.

Writes downloads.csv (a row per day, version, edition and kind that grew) and downloads_state.json
(the totals the next run starts from) beside itself. Standard library only."""

from __future__ import annotations

import csv
import datetime
import json
import os
import re
import sys
import urllib.request

REPO = "Anjok07/ultimatevocalremovergui"
HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "downloads.csv")
STATE = os.path.join(HERE, "downloads_state.json")
FIELDS = ["date", "days", "line", "version", "edition", "kind", "downloads"]


def fetch_releases(token: str | None = None) -> list[dict]:
    request = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=100",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "uvr-downloads"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def group(tag: str, name: str) -> tuple[str, str, str, str] | None:
    """(line, version, edition, kind) of a release file. None for an installer's .bin parts and checksum
    files, which aren't downloads of their own. The stats page sorts the files the same way."""
    n = name.lower()
    if n.endswith((".bin", ".txt")):
        return None
    kind = "patch" if re.search("patch|update", n) and "full" not in n else "full"
    if "macos_arm64" in n:
        edition = "Mac (Apple Silicon)"
    elif "macos" in n or ".dmg" in n:
        edition = "Mac (Intel)"
    elif "rtx50" in n:
        edition = "RTX 50"
    elif "amd" in n:
        edition = "AMD"
    elif "directml" in n:
        edition = "DirectML"
    else:
        edition = "Regular"
    version = ("v" + tag if tag[:1].isdigit() else tag).replace("-GUI", "")
    return ("UVR6" if tag.startswith("v6.") else "UVR5", version, edition, kind)


def grown(releases: list[dict], before: dict[str, int]) -> dict[tuple, int]:
    """Each group's growth since ``before`` (file id to total). A replaced file has a new id and starts
    at 0 on GitHub, so all of its total is new. A total that went down counts as no growth."""
    out: dict[tuple, int] = {}
    for release in releases:
        for asset in release.get("assets") or []:
            key = group(release["tag_name"], asset["name"])
            if key is None or release.get("draft"):
                continue
            more = int(asset["download_count"]) - int(before.get(str(asset["id"]), 0))
            if more > 0:
                out[key] = out.get(key, 0) + more
    return out


def totals(releases: list[dict]) -> dict[str, int]:
    return {str(a["id"]): int(a["download_count"]) for r in releases if not r.get("draft")
            for a in r.get("assets") or [] if group(r["tag_name"], a["name"])}


def read_rows() -> list[dict]:
    if not os.path.isfile(TABLE):
        return []
    with open(TABLE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(releases: list[dict] | None = None, today: datetime.date | None = None) -> int:
    """Run shortly after midnight UTC: what grew since the last run belongs to the day that just ended.
    The first run only writes the starting point. A second run on the same day adds to that day."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    date = today - datetime.timedelta(days=1)
    if releases is None:
        releases = fetch_releases(os.environ.get("GITHUB_TOKEN"))
    if not totals(releases):
        print("no release files in the answer, nothing written")
        return 1
    rows, state = read_rows(), None
    if os.path.isfile(STATE):
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
    if state:
        days = max(1, (date - datetime.date.fromisoformat(state["date"])).days)
        known = {(r["date"], r["line"], r["version"], r["edition"], r["kind"]): r for r in rows}
        for key, n in sorted(grown(releases, state["files"]).items()):
            row = known.get((date.isoformat(), *key))
            if row:
                row["downloads"] = str(int(row["downloads"]) + n)
            else:
                rows.append(dict(zip(FIELDS, (date.isoformat(), str(days), *key, str(n)))))
    with open(TABLE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with open(STATE, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"date": date.isoformat(), "files": {**(state or {}).get("files", {}), **totals(releases)}}, f, indent=0)
        f.write("\n")
    print(f"{date}: {sum(int(r['downloads']) for r in rows if r['date'] == date.isoformat())} downloads" if state else f"{date}: starting point")
    return 0


if __name__ == "__main__":
    sys.exit(main())
