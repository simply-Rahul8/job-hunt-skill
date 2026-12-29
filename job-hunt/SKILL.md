---
name: job-hunt
description: Job-search agent for India-based tech job seekers (city, experience band and skills come from ~/job-hunt-data; default city Hyderabad). Sweeps LinkedIn, Naukri and company career sites for every employer (priority 1 product MNCs, 2 startups, 3 service/mid-size; none excluded) since the last successful search (one checkpoint timestamp), scores each job by mapping resume skills to JD skills, publishes them to a local dashboard, then on the user's instruction tailors a resume per job to ATS 90+, applies, and moves the job to Applied. Use whenever the user says "search for more jobs", "run the job hunt", "any new jobs since last time", "continue the job hunt", "search jobs", "find me jobs", "job hunt", "any new vacancies", "score this job", "tailor my CV for <company>", "apply to ...", "applied to #2", "job status", or pastes a job description or URL and asks if it fits, even if they never say "job-hunt".
---

# Job hunt

A job-search agent for the user. It finds vacancies in their city (or remote within India), scores them against their resume, tracks what has been seen, and tailors the CV on request. Who the user is, where they search and what they want all live in their data folder, never in this skill.

## Files

All personal data lives in `~/job-hunt-data/` (outside the skill so the skill stays shareable; `JOB_HUNT_DATA` points elsewhere):

| Path | Purpose |
|---|---|
| `profile.json` | Name, contact details, resume path, related skills, CV settings. Read it first every session. |
| `checkpoint.json` | Search preferences (city, experience band, designations, skill keywords), `application_answers`, and `last_run`. |
| `cv_base.md` | Master CV in markdown. Longer than the target page count by design. |
| `db/jobs.json` | Every job seen. Touch it only through `jobs_db.py`, because the file grows large and the script keeps IDs consistent. |
| `sweep/` | Search engine: plan, browser collectors, career-site feeds, merge and scoring, dashboard builder. |
| `dashboard/` | Local dashboard (`index.html` + generated `data.js`). |
| `tmp/` , `output/` | Tailored CV markdown and rendered PDFs. |
| `venv/` | Python env with fpdf2. |

If `profile.json` still holds the template values ("Your Full Name", "you@example.com") or `cv_base.md` is the template, stop and help the user fill them in before searching: ask for their resume, then write `cv_base.md` from it and set the profile and `checkpoint.json` preferences with them.

Scripts live in this skill's `scripts/` folder. Run them from `~/job-hunt-data` with the data venv (`venv/Scripts/python` on Windows, `venv/bin/python` on macOS/Linux):

```
cd ~/job-hunt-data
PY=venv/Scripts/python; S=~/.claude/skills/job-hunt/scripts
$PY $S/jobs_db.py status
$PY $S/jobs_db.py find "<company>" "<title>"      # prints job_id or false
$PY $S/jobs_db.py add --title "..." --company "..." --url "..." --score 8 --status new --source manual \
   --location "..." --salary "..." --work-model hybrid --reasons "r1" "r2" --missing-skills "gap" --notes "..."
$PY $S/jobs_db.py list <status>                   # new|skipped|tailored|applied|rejected|interviewing
$PY $S/jobs_db.py update <job_id> status applied
$PY $S/jobs_db.py update <job_id> date_applied 2026-11-19
$PY $S/jobs_db.py get <job_id>
$PY $S/jobs_db.py delete <job_id>
```

If `venv/` is missing: `python -m venv venv && venv/Scripts/pip install fpdf2`.

## Run a search (the full workflow)

Say "search for more jobs" / "run the job hunt". One run = every source, every employer, only postings since the last successful search. Do the phases in order; a skipped source is a missed opportunity.

### Phase 0: recall preferences

1. `$PY $S/checkpoint.py show`. `preferences` holds the current rules (city, `min_exp_years`-`max_exp_years` band, pay band, designations, skill keywords, ATS 90+).
2. If a memory tool is available, search it for anything the user said about job-hunt preferences since the checkpoint was last edited. A newer preference wins: save it with `checkpoint.py set preferences.<key> <json>` before searching, and tell the user which one you picked up.
3. Read `references/apply-playbook.md` if this run may include applying.

### Phase 1: start the run and plan it

```
$PY $S/checkpoint.py start            # records run_started; prints the window
python ~/job-hunt-data/sweep/plan.py  # window, queries, career sites, browser config
```

The window is "since the start of the last successful search" plus 2 h, or `posted_within_hours` (72) when there has been none, capped at 30 days. Clear last run's inputs so old postings don't leak in: `cd ~/job-hunt-data/sweep && rm -rf ingest_prev careers3_prev.json && mv ingest ingest_prev; mv careers3.json careers3_prev.json` (ignore 'no such file'). Then start the receiver in the background: `python ~/job-hunt-data/sweep/receiver2.py` (port 8767, writes `sweep/ingest/`).

### Phase 2: collect (browser, foreground tab, signed-in Chrome)

Load the Chrome tools in one ToolSearch call; `tabs_context_mcp` first; work in your own tab and keep it selected (background tabs freeze).

| Source | How | Done when |
|---|---|---|
| LinkedIn | open linkedin.com/jobs, paste the `plan.py --js` line + `sweep/browser/linkedin.js`; `__L.reset()` once; repeat `await __L.runBatch()`, then repeat `await __L.runJDs()`; then `__L.send(0)`, `__L.send(1)`... | `pending` 0, `left` 0, `send` returns `done: true`; note `empty` (descriptions that failed twice) and `capped` (queries that hit the page limit) |
| Naukri | naukri.com, same config line + `browser/naukri.js`; `__N.reset()`; repeat `await __N.collect()`; repeat `await __N.runJDs()`; `__N.send(n)` | `pending` 0, `left` 0, `done: true`; note `empty` and `capped` |
| Workday career sites | for each site `plan.py` lists: open it, paste config + `browser/workday.js`, `await __wd('<Company>')` | one `ingest/wd_*.json` per site |
| Other career sites | `JH_WINDOW_HOURS=<window> python sweep/careers.py` (Amazon, Microsoft, Apple, Oracle; add `--workday` only to retry Workday from Python, which usually gets 429) | `sweep/careers3.json` written |

Order inside each source is priority order: company-name queries for priority-1 MNCs first, then designation and skill keywords (which return startups and service/mid-size firms too). Nothing is dropped for its employer.

Browser rules learned the hard way: ~25 pages per call, then let it return (a call that waits more than ~30 s times out); if the tab slows, reload and restore with `new Function(localStorage.getItem('__jh_lib_li'))()` (or `__jh_lib_nk`); never leave the tab on the receiver page (it goes back by itself); a JS result containing `=`/`&` can be blocked, so return short summaries.

### Phase 3: merge, score, publish

```
python ~/job-hunt-data/sweep/build_data.py    # joins sources, scores, writes dashboard/data.js
```

`merge.py` groups the same job across LinkedIn/Naukri/portal, scores it, applies the guardrails below and marks every tracker application as Applied. Shortlist and Pending jobs from earlier runs stay on the dashboard for 14 days (`KEEP_DAYS` in build_data.py), marked "From an earlier run". Then add each Shortlist and Pending job to the tracker with `jobs_db.py add` (dedupe with `jobs_db.py find`), and show the user the top `preferences.top_n` in a table: priority, relevance %, title, company, experience asked, posted, sources found, URL.

Serve the dashboard with `python -m http.server 8765 --bind 127.0.0.1 --directory ~/job-hunt-data/dashboard` and open http://127.0.0.1:8765/.

### Phase 4: close the run

Only if every source in Phase 2 finished with `pending` 0 and `left` 0, and any `empty` / `capped` counts and failed career sites are written down and the user accepted them: `$PY $S/checkpoint.py touch`. That copies `run_started` into `last_run`, the one checkpoint timestamp. If the run crashed or a source was skipped, don't touch: the next run then re-covers the same window. Report: sources read, listings seen, jobs per tab, anything that failed.

## Guardrails (inclusive by design)

The rule is "don't miss anything close to the skill set or designation", so guardrails only remove what can't fit:

- **Never by employer.** Company type sets the order (1 product MNC, 2 startup, 3 service/mid-size), never a filter. Add new startups to `STARTUP` in `merge.py`.
- **Location:** `preferences.location_regex` (the user's city, or remote / work from home / pan-India).
- **Titles skipped before reading** (`plan.py SKIP_TITLE`): principal/staff/director/VP/architect/manager-level roles, and sales, HR/recruiting, finance, legal, marketing, customer support or non-tech trades unless the title also says engineer/developer/scientist ("Marketing Automation Engineer" is read). Everything else is opened and read; "Senior" titles are read last, not skipped, because some ask only 3 years.
- **Title filters never beat skills:** an analyst/consultant/specialist/lead title with 60%+ skill match goes to Pending with the reason, not Filtered.
- **Same company, same title, same source = different jobs.** Only postings from different sources are merged into one row.
- **Experience:** the smallest stated minimum must be `max_exp_years` or less (and a stated maximum at least `min_exp_years`); 15+ is treated as a company blurb, not a requirement; a job that states none is kept as "not stated".
- **Dealbreakers:** internships, apprentice/graduate programmes, agency fees charged to the candidate.
- **Pay:** rarely listed, so never used to drop a job; write "not listed".
- **Freshness:** only postings inside the checkpoint window; Naukri cards are re-checked because its own filter lets old reposts through.

## Relevance score (skills, not titles)

`relevance % = JD skills named on the user's actual resume / JD skills known to the lexicon` (`sweep/lexicon.py`, ~113 skills). The resume's skills are read from the resume file each run (`profile.json cv.resume_path`, default `cv_base.md`; `JH_RESUME` overrides); related skills the user has but the resume doesn't name (`profile.json scoring.related_skills`) also count and are listed as "Related skills, counted" in the job drawer (`exactPct` keeps the resume-wording-only share). The dashboard's Shortlist tab has a "Top match 80%+" filter (score >= 80, every company priority, highest first). A job naming fewer than 5 known skills gets no score and goes to Pending for the user to read.

| Tab | Rule |
|---|---|
| Shortlist | 60%+ (with fewer than 8 known JD skills the reason says "check the description"), experience fits |
| Pending | description not read (Naukri tags alone don't count as read), too few known skills, near miss 45-59%, or a title filter overridden by a strong skill match |
| Applied | in the tracker as applied |

Each job's drawer lists matched, missing and related skills. If the user's skills change, they update the resume; the next run reads it.

Preferences that live in code, not `checkpoint.json` (change them there if the user asks): the 60/45 thresholds (`merge.py`), Top match 80 (`TOP` in `dashboard/index.html`), carry-over 14 days (`build_data.py`). `checkpoint.json` drives the window, city, experience band, designations and skill keywords.

## Apply (only on the user's instruction)

For each job the user names ("apply to 1, 3", "apply to all shortlist above 75"):

1. Save the JD text to `tmp/<slug>_jd.txt` (from the posting with `get_page_text`).
2. Tailor: write `tmp/<cv.filename_prefix>_<slug>.md` from `cv_base.md` (summary in the JD's language, skills grouped the way the JD groups them, bullets reordered). Render with `render_cv.py`.
3. Score: `python sweep/ats.py tmp/<cv.filename_prefix>_<slug>.md tmp/<slug>_jd.txt`. Target **90+**. Raise it only by naming skills the user truly has in the JD's own words (e.g. "REST APIs", "CI/CD"). If 90 can't be reached truthfully, stop and tell the user the score and the missing skills; never add a skill, tool, employer or number that isn't in `cv_base.md`.
4. Fill the form per `references/apply-playbook.md` (answers from `checkpoint.json application_answers`). The user signs in and types passwords and IDs; terms, consents and the final Submit each need the user's clear yes for that job.
5. Right after submitting: `jobs_db.py update <id> status applied` and `date_applied <today>`. That runs `sweep/sync_dashboard.py`, which moves the job to the Applied tab. Confirm it moved before the next job.

## Tailor a CV

When the user says "tailor 1, 3" or "tailor for <company>":

1. Read `~/job-hunt-data/cv_base.md`.
2. Rewrite the Professional Summary for the role, mirroring its language. This is the highest-value change.
3. Reorder and cherry-pick bullets to fit `cv.page_length` pages. Keep every employer in `cv.required_employers`. Keep the headline from `cv.headline` unchanged. Don't invent experience; reword, reorder and emphasise only. Use a flat bullet list under each role.
4. Write `tmp/<cv.filename_prefix>_<company-slug>.md`, then render immediately:
   `venv/Scripts/python ~/.claude/skills/job-hunt/scripts/render_cv.py tmp/<file>.md output/<file>.pdf`
5. The script prints the page count. If it differs from `cv.page_length`, trim weaker bullets and re-render until it matches.
6. Score it against the JD: `python sweep/ats.py tmp/<file>.md tmp/<slug>_jd.txt` (target 90+; see Apply step 3 for the truthfulness rule).
7. Then `jobs_db.py update <job_id> status tailored`. No cover letter unless asked.

## Track status

- "applied to 2" → status `applied` and `date_applied` today.
- "skip all" → status `skipped` for the shown jobs.
- "status" → `jobs_db.py status`.
- "score this" with a pasted description or URL → extract title, company, location, salary and work model, score it, ask whether to tailor, add with `--source manual`.

## Rules that matter

- **Resume look and checks:** the resume is monochrome, all black (`render_cv.py` sets every colour to black); never add colour. After every render run `python ~/.claude/skills/job-hunt/scripts/check_cv.py <pdf>` (system python, needs pymupdf): it fails if any line is cut off at the page edge or any text is not black, and writes page PNGs. Look at page 1 yourself before showing it. **Before any email or upload, show the user the rendered PDF and the mail text and wait for their OK**; a delivered email cannot be recalled. ATS score does not check layout.
- **Never submit an application, send a message or email, or fill an application form** without the user's explicit yes for that specific job. Tailoring and tracking are fine. Applying is outward-facing and can't be undone.
- **Never guess salary.** Ask the user before filtering on pay.
- **Never name anything in `cv.never_name`** (for example a client under NDA) in any CV, summary, note or output file. Describe that work generically ("learning platform", "client-facing web application").
- Use the email and phone in `profile.json`; don't pull contact details from elsewhere.
- Keep the table to roles the user could realistically join in their city (onsite, hybrid, or remote).

## Dashboard sync

`~/job-hunt-data/dashboard` (http://127.0.0.1:8765/, polls data.js every 20 s) shows each job's decision. Any `jobs_db.py update <id> status applied` (or `date_applied`) automatically runs `~/job-hunt-data/sweep/sync_dashboard.py`, which moves that job from Shortlist / Near miss to Applied. Always record an application with `jobs_db.py` right after submitting it so the dashboard follows.
