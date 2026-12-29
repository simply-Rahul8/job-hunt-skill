"""Checkpoint for job-hunt: preferences plus last-run time, kept in ~/job-hunt-data/checkpoint.json.

    python checkpoint.py show     # prints the checkpoint and the search window since last_run
    python checkpoint.py start    # call when a search starts: remembers the start time
    python checkpoint.py touch    # call only after a successful search: last_run = that start time

One timestamp, last_run: the start of the last search that finished successfully. Using the start
(not the end) means postings made while a long sweep was running are searched again next time.
    python checkpoint.py set <dotted.key> <json-value>   # e.g. set preferences.salary_lpa_max 7
"""
import json
import math
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PATH = Path(os.environ.get("JOB_HUNT_DATA") or Path.home() / "job-hunt-data") / "checkpoint.json"


def load():
    return json.loads(PATH.read_text(encoding="utf-8"))


def save(cp):
    PATH.write_text(json.dumps(cp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def window(cp):
    """Hours since last_run plus a 2 h margin. No last_run yet: the preferred posting age (72 h).
    Capped at 30 days (Naukri's longest filter) so a long break still misses nothing."""
    if not cp.get("last_run"):
        hours = cp["preferences"].get("posted_within_hours", 72)
    else:
        hours = (datetime.now(timezone.utc) - datetime.fromisoformat(cp["last_run"])).total_seconds() / 3600 + 2
    hours = max(1, min(hours, 24 * 30))
    days = math.ceil(hours / 24)
    now = datetime.now().astimezone()
    return {
        "from": cp.get("last_run") or (now - timedelta(hours=hours)).isoformat(timespec="minutes"),   # what the user asked for: since the last successful search
        "to": now.isoformat(timespec="minutes"),
        "hours_since_last_run": round(hours, 1),   # includes the 2 h overlap, so a posting made just before last_run is never missed
        "linkedin_f_TPR": f"r{int(hours * 3600)}",
        "indeed_fromage": 1 if days <= 1 else 3 if days <= 3 else 7,
        "naukri_jobAge": days,
    }


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    cp = load()
    if cmd == "show":
        print(json.dumps(cp, indent=2, ensure_ascii=False))
        print("WINDOW", json.dumps(window(cp)))
    elif cmd == "start":
        cp["run_started"] = datetime.now().astimezone().isoformat(timespec="seconds")
        save(cp)
        print("run_started =", cp["run_started"], "| WINDOW", json.dumps(window(cp)))
    elif cmd == "touch":
        if not cp.get("run_started"):
            sys.exit("no run_started: call 'start' at the beginning of the search, then 'touch' after it succeeds")
        cp["last_run"] = cp.pop("run_started")
        save(cp)
        print("last_run =", cp["last_run"])
    elif cmd == "set":
        node = cp
        *path, leaf = sys.argv[2].split(".")
        for k in path:
            node = node[k]
        node[leaf] = json.loads(sys.argv[3])
        save(cp)
        print("set", sys.argv[2])
    else:
        sys.exit(__doc__)
