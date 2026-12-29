"""Push tracker applications into the dashboard: any job with status 'applied' in db/jobs.json
moves to decision 'applied' in dashboard/data.js (out of Shortlist / Near miss / etc.).
Rows for applications the dashboard never had are appended. Safe to run repeatedly.
jobs_db.py runs this automatically after every status/date_applied update."""
import difflib, json, os, re, sys, datetime as dt

HOME = os.environ.get('JOB_HUNT_DATA') or os.path.join(os.path.expanduser('~'), 'job-hunt-data')
DB = os.path.join(HOME, 'db', 'jobs.json')
DATA = os.path.join(HOME, 'dashboard', 'data.js')
norm = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', (s or '').lower())).strip()
same_co = lambda a, b: norm(a).startswith(norm(b)) or norm(b).startswith(norm(a))


def main():
    if not os.path.exists(DATA): return 0
    s = open(DATA, encoding='utf-8').read()
    d = json.loads(s[s.index('{'):s.rindex('}') + 1])
    jobs = d['jobs']
    changed = 0
    for t in json.load(open(DB, encoding='utf-8')):
        if t.get('status') != 'applied': continue
        when = t.get('date_applied') or dt.date.today().isoformat()
        best, ratio = None, 0.0
        for r in jobs:
            if not same_co(r['company'], t['company']): continue
            q = difflib.SequenceMatcher(None, norm(r.get('title_clean') or r['title']), norm(t['title'])).ratio()   # title shown may carry "(N postings)"
            if q > ratio: best, ratio = r, q
        if best is not None and ratio >= 0.8:
            if best['decision'] != 'applied':
                best['decision'] = 'applied'; best['reason'] = f'Applied on {when} (from your tracker).'; changed += 1
        else:
            u = t.get('url') or ''
            srcs = {k: {'status': 'not checked'} for k in ('linkedin', 'naukri', 'portal')}
            if u: srcs['naukri' if 'naukri.com' in u else 'linkedin' if 'linkedin.com' in u else 'portal'] = {'status': 'found', 'url': u}
            jobs.append({'company': t['company'], 'title': t['title'], 'location': t.get('location') or '', 'posted': '', 'exp': 'not recorded', 'score': None,
                         'decision': 'applied', 'reason': f'Applied on {when} (from your tracker).', 'matchN': 0, 'have': [], 'gaps': [],
                         'salary': t.get('salary') or 'not listed', 'sources': srcs}); changed += 1
    if changed:
        d['run']['updated'] = dt.datetime.now().strftime('%Y-%m-%d %H:%M')
        tmp = DATA + '.tmp'
        open(tmp, 'w', encoding='utf-8').write('window.DATA = ' + json.dumps(d, ensure_ascii=False, indent=1) + ';\n')
        os.replace(tmp, DATA)
    return changed


if __name__ == '__main__':
    n = main()
    print(f'dashboard synced: {n} job(s) moved to Applied')
