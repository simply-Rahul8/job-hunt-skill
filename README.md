# job-hunt: a Claude Code skill for the Indian tech job search

Tell Claude Code "search for more jobs" and it sweeps LinkedIn, Naukri and big-company career sites for postings since your last search, scores every job by how many of its skills are on your resume, and shows them on a local dashboard. When you pick jobs, it tailors your resume per job to an ATS score of 90+ (truthfully, only skills you have), helps fill the application, and tracks what you applied to.

- Every employer is kept, ranked: 1 product MNCs, 2 startups, 3 service and mid-size firms.
- Matching is by skills, not job titles: ~113 known skills, read from your own resume.
- Nothing is submitted, emailed or agreed to without your yes for that job.

## What you need

- [Claude Code](https://claude.com/claude-code) with the **Claude in Chrome** extension, signed in to LinkedIn in that Chrome.
- Python 3.10+.
- Windows for PDF resumes as-is: `render_cv.py` uses Arial from `C:/Windows/Fonts` (on macOS/Linux, change `FONT_DIR` in it to a folder holding `arial.ttf`).

## Install

```bash
git clone https://github.com/simply-Rahul8/job-hunt-skill.git
cd job-hunt-skill
cp -r job-hunt ~/.claude/skills/        # the skill
cp -r job-hunt-data ~/                   # your data folder (skip if ~/job-hunt-data already exists)
cd ~/job-hunt-data
python -m venv venv
venv/Scripts/pip install fpdf2           # macOS/Linux: venv/bin/pip
pip install pymupdf                      # for the resume layout check
```

Windows PowerShell instead of `cp`: `Copy-Item -Recurse job-hunt $HOME\.claude\skills\job-hunt` and `Copy-Item -Recurse job-hunt-data $HOME\job-hunt-data`.

## Make it yours

Everything personal lives in `~/job-hunt-data`, never in the skill. The easiest way: open Claude Code and say **"set up my job hunt"**, then give it your resume. Or edit by hand:

| File | Fill in |
|---|---|
| `cv_base.md` | Your full resume in the template's markdown layout. Your skills are read from it. |
| `profile.json` | Name, contact, `related_skills` (skills you have that the resume doesn't name), CV settings. |
| `checkpoint.json` | `preferences`: city, experience band, pay band, designations and skill keywords to search; `application_answers` for forms. |

Defaults search **Hyderabad** (plus remote within India) for a 2-3 year profile. For another city, change `city`, `city_full`, `location_regex`, `linkedin_geo_id` (the `geoId` in a LinkedIn job-search URL for your city) and `naukri_locs` (the slug and `l=` value from a Naukri search URL).

## Use

In Claude Code:

- "search for more jobs" / "run the job hunt": full sweep, then the top matches in a table.
- "tailor my CV for job 3" / "apply to 1 and 4": tailored PDF, ATS score, guided application.
- "applied to 2", "job status", or paste a job link and ask "does this fit?"

The dashboard: `python -m http.server 8765 --bind 127.0.0.1 --directory ~/job-hunt-data/dashboard`, then open http://127.0.0.1:8765/.

## Good to know

- The ATS score is an estimate (format, structure, content, keyword coverage), not any employer's real system.
- The sweep reads job sites through your own signed-in browser, at a human-ish pace. Use it for your own search and within each site's terms.
- Don't commit your `~/job-hunt-data`: it holds your resume, contact details and salary answers.
