# Job-hunt sweep

The full workflow is in `~/.claude/skills/job-hunt/SKILL.md` ("Run a search"). Every script reads your settings through `config.py` (`~/job-hunt-data/checkpoint.json` preferences and `profile.json`; `JOB_HUNT_DATA` points elsewhere).

| File | Role |
|---|---|
| config.py | data folder, city, experience band shared by the scripts below |
| plan.py | prints the checkpoint window, all queries, the Workday sites and the browser config line (`--js`) |
| browser/linkedin.js, naukri.js, workday.js | browser-side collectors; hand data to receiver2.py |
| receiver2.py | local receiver on :8767, writes ingest/<name>.json, then sends the browser back |
| careers.py | Amazon, Microsoft (Eightfold), Apple, Oracle feeds from Python; window from JH_WINDOW_HOURS |
| lexicon.py | ~113 skills; reads your resume's skills, scores a JD, parses experience |
| merge.py | joins sources, company tier (1 MNC, 2 startup, 3 service/mid-size), guardrails, decisions |
| build_data.py | writes ../dashboard/data.js (JH_DATA_OUT to write elsewhere for a dry run) |
| sync_dashboard.py | moves tracker applications to the Applied tab (jobs_db.py runs it) |
| ats.py | ATS estimate for one tailored resume against one JD (target 90+) |

Dry run without touching the dashboard: `JH_INGEST=<fixture dir> JH_CAREERS=<none> JH_DATA_OUT=<tmp>/data.js python build_data.py`
