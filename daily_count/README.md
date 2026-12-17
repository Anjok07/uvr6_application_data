# UVR6 anonymous daily count

How many copies of UVR6 were opened each day (UTC). Each copy counts once a day at most.

It's anonymous. Once a day, each copy fetches one tiny file of the [daily-count release](https://github.com/Anjok07/uvr6_application_data/releases/tag/daily-count), the same kind of request UVR6 makes to check for updates, and GitHub counts the downloads. No ID and nothing about the person or their computer is sent, so the count can't tell one copy from another or follow a copy from day to day. Copies that are offline, or have the count turned off in the Settings Guide, aren't counted.

**Last day:** 2  
**Average of the last 2 days:** 2

```mermaid
xychart-beta
    title "Copies of UVR6 opened per day"
    x-axis ["12-15", "12-16"]
    y-axis "Copies"
    line [2, 2]
```

| Day (UTC) | Windows | Mac | Linux | All |
|---|---:|---:|---:|---:|
| 2026-12-16 | 0 | 2 | 0 | 2 |
| 2026-12-15 | 2 | 0 | 0 | 2 |

Every day since the start is in [history.csv](history.csv).
