import json, os, re, sys, urllib.parse, datetime as dt
from collections import Counter, defaultdict
SP = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SP)
import merge, lexicon
from config import HOME, CP, PREF, CITY, MAX_EXP, MIN_EXP
Q = urllib.parse.quote(CITY)
J, posts = merge.jobs, merge.posts
NK, LI = merge.NK, merge.LI
now = dt.datetime.now()

def ph(h):
    if h is None: return ''
    return '<1 h ago' if h < 1 else f'{round(h)} h ago' if h < 24 else f'{round(h / 24)} day{"s" if round(h / 24) != 1 else ""} ago'

li_cos = {merge.canon(c) or c for c in (LI or {}).get('cos', [])}
nk_cos = {merge.canon(c) or c for c in (NK or {}).get('companyQueries', [])}
PORTAL_URL = {'Amazon': f'https://www.amazon.jobs/en/search?loc_query={Q}', 'Microsoft': f'https://apply.careers.microsoft.com/careers?location={Q}', 'FactSet': 'https://factset.wd108.myworkdayjobs.com/FactSetCareers',
              'Apple': 'https://jobs.apple.com/en-in/search', 'ServiceNow': f'https://careers.servicenow.com/jobs/?location={Q}', 'Google': f'https://www.google.com/about/careers/applications/jobs/results?location={Q}',
              'Cisco': 'https://jobs.cisco.com', 'Oracle': 'https://careers.oracle.com/jobs/#en/sites/jobsearch'}
for w in merge.WD:
    if w: PORTAL_URL[merge.canon(w['company']) or w['company']] = 'https://' + w.get('host', '') + '/' + (w.get('site') or '')
PS = merge.portal_status

def src(job, key):
    s = job['src'][key]
    if s: return {'status': 'found', 'url': s['url']}
    lab = job['company']
    if key == 'linkedin': return {'status': 'not found' if lab in li_cos else 'not checked'}
    if key == 'naukri': return {'status': 'not found' if lab in nk_cos else 'not checked'}
    p = PS.get(lab)
    if not p: return {'status': 'not checked', 'note': 'company career site not reachable from this run'}
    return {'status': 'not found' if p[0] == 'ok' else 'failed', 'note': p[1], 'url': PORTAL_URL.get(lab)}

rows = []
for j in sorted(J, key=lambda j: (j['tier'], -(j['score'] if j['score'] is not None else -1), j['company'])):
    rows.append({'company': j['company'], 'tier': j['tier'], 'title': j['title'] + (f" ({j['nposts']} postings)" if j['nposts'] > 3 else ''), 'title_clean': j['title'],
                 'first_seen': now.strftime('%Y-%m-%d'), 'location': j['location'][:48], 'posted': ph(j['posted']) or j['posted_txt'],
                 'exp': j['exp'], 'score': j['score'], 'decision': j['decision'], 'reason': j['reason'], 'matchN': j['matchN'], 'have': j['have'], 'gaps': j['gaps'], 'related': j['related'],
                 'salary': j.get('sal') or 'not listed', 'walkin': j.get('walkin', False),
                 'sources': {k: src(j, k) for k in ('linkedin', 'naukri', 'portal')}})

import difflib
OUT = os.environ.get('JH_DATA_OUT') or os.path.join(HOME, 'dashboard', 'data.js')
same = lambda a, b: a['company'].lower() == b['company'].lower() and difflib.SequenceMatcher(None, merge.norm(a.get('title_clean') or a['title']), merge.norm(b.get('title_clean') or b['title'])).ratio() >= 0.9

# earlier runs' Shortlist / Pending jobs stay on the dashboard for 14 days (each run only reads postings since the checkpoint)
KEEP_DAYS = 14
if os.path.exists(OUT):
    _s = open(OUT, encoding='utf-8').read(); prev = json.loads(_s[_s.index('{'):_s.rindex('}') + 1]).get('jobs', [])
    for r in prev:
        seen = r.get('first_seen') or now.strftime('%Y-%m-%d')
        if r.get('decision') in ('shortlist', 'pending') and (now - dt.datetime.strptime(seen, '%Y-%m-%d')).days <= KEEP_DAYS and not any(same(r, x) for x in rows):
            rows.append({**r, 'first_seen': seen, 'reason': r['reason'] if r['reason'].startswith('From an earlier run') else f"From an earlier run ({seen}). {r['reason']}"})

# applications in the tracker that this run did not cover (non-MNC employers and similar)
for t in merge.load(os.path.join(HOME, 'db', 'jobs.json')) or []:
    if t.get('status') != 'applied': continue
    lab = (merge.canon(t['company']) or t['company']).lower()
    match = [r for r in rows if r['company'].lower() == lab and difflib.SequenceMatcher(None, merge.norm(r.get('title_clean') or r['title']), merge.norm(t['title'])).ratio() >= 0.85]
    if any(r['decision'] == 'applied' for r in match): continue
    if match:   # a carried-over Shortlist/Pending row the user has since applied to moves to Applied
        match[0]['decision'], match[0]['reason'] = 'applied', f"Applied on {t.get('date_applied') or 'an earlier date'} (from your tracker)."; continue
    u = t.get('url') or ''
    srcs = {k: {'status': 'not checked'} for k in ('linkedin', 'naukri', 'portal')}
    if u: srcs['naukri' if 'naukri.com' in u else 'linkedin' if 'linkedin.com' in u else 'portal'] = {'status': 'found', 'url': u}
    rows.append({'company': t['company'], 'tier': merge.tier(t['company']), 'title': t['title'], 'location': t.get('location') or CITY, 'posted': '', 'exp': 'not recorded', 'score': None, 'decision': 'applied',
                 'reason': f"Applied on {t.get('date_applied')} (from your tracker). Not in this run's listings, so no skill score.", 'matchN': 0, 'have': [], 'gaps': [], 'salary': t.get('salary') or 'not listed', 'sources': srcs})

# ---------- companies ----------
cnt_li, cnt_nk, cnt_pt = Counter(), Counter(), Counter()
for p in posts:
    lab = p['label']; {'linkedin': cnt_li, 'naukri': cnt_nk, 'portal': cnt_pt}[p['src']][lab] += 1
companies = []
for label, _ in merge.CO:
    p = PS.get(label)
    companies.append({'name': label, 'type': 'mnc', 'tier': 1, 'why': f'Priority 1: big product MNC with a {CITY} office', 'linkedin': cnt_li[label],
                      'naukri': {'status': 'found' if cnt_nk[label] else ('not found' if label in nk_cos else 'not checked'), 'note': f'{cnt_nk[label]} fresh postings'} if True else None,
                      'portal_url': PORTAL_URL.get(label),
                      'portal': {'status': 'found' if cnt_pt[label] else ('not found' if p and p[0] == 'ok' else 'failed' if p else 'not checked'), 'note': (p[1] if p else 'career site not reachable from this run')}})
# every other employer is kept and searched after the MNCs: startups second, service / mid-size third
others = {}
for p in posts:
    if p['label'] not in dict(merge.CO): others.setdefault(p['label'], merge.tier(p['label']))
for nm, t in sorted(others.items(), key=lambda kv: (kv[1], -(cnt_li[kv[0]] + cnt_nk[kv[0]]), kv[0])):
    companies.append({'name': nm, 'type': 'startup' if t == 2 else 'mnc' if t == 1 else 'services', 'tier': t, 'why': f'Priority {t}: {merge.TIER[t].lower()}', 'linkedin': cnt_li[nm],
                      'naukri': {'status': 'found' if cnt_nk[nm] else 'not checked', 'note': f'{cnt_nk[nm]} fresh postings'},
                      'portal': {'status': 'found' if cnt_pt[nm] else 'not checked', 'note': 'career site is searched for priority 1 companies first'}})

# ---------- queries ----------
queries = []
if LI: queries += [{'source': 'LinkedIn', 'query': f"Company sweep: {len(LI.get('cos', []))} product MNC names", 'filters': f'{CITY}, posted in the search window', 'scanned': LI['counts'].get('companyCards'), 'new': None, 'note': 'Company name as keyword; cards then filtered to the employer.'},
                   {'source': 'LinkedIn', 'query': f"Skill sweep: {len(LI.get('kws', []))} designation and skill keywords", 'filters': f'{CITY}, posted in the search window', 'scanned': LI['counts'].get('keywordCards'), 'new': None, 'note': ', '.join(LI.get('kws', []))},
                   {'source': 'LinkedIn', 'query': 'Descriptions read', 'filters': 'product-MNC cards, non-senior titles', 'scanned': LI['counts'].get('jdsRead'), 'new': None, 'note': 'Opened each posting in a hidden frame and read the full text.'}]
if NK: queries += [{'source': 'Naukri', 'query': f"Skill sweep: {NK['counts']['keywordQueries']} keywords", 'filters': f'{CITY}, search window (re-checked per card)', 'scanned': NK['counts']['seen'], 'new': NK['counts']['fresh'], 'note': 'Naukri\'s own date filter lets old reposts through, so each card\'s posted date was re-checked.'},
                   {'source': 'Naukri', 'query': f"Company sweep: {NK['counts']['companyQueries']} product MNC names", 'filters': 'same', 'scanned': None, 'new': None, 'note': 'Skill keywords mostly return staffing firms, so MNCs were searched by name.'}]
for r in merge.CAR:
    queries.append({'source': r['company'] + ' careers', 'query': f'All {CITY} listings, newest first', 'filters': 'posted in the search window', 'scanned': r['scanned'], 'new': len([j for j in r['jobs'] if 'error' not in j]), 'note': '' if r['status'] == 'ok' else ('FAILED: ' + r['status'])})
for w in merge.WD:
    if w: queries.append({'source': w['company'] + ' careers', 'query': f'All {CITY} listings, newest first', 'filters': 'posted in the search window', 'scanned': w.get('scanned', 0), 'new': len(w.get('jobs', [])), 'note': w.get('note') or ('' if w.get('status', 'ok') == 'ok' else 'FAILED: ' + str(w.get('status')))})
for extra in json.load(open(os.path.join(SP, 'portal_notes.json'))) if os.path.exists(os.path.join(SP, 'portal_notes.json')) else []:
    queries.append(extra)

# Companies view: drop product MNCs whose career site could not be read (their jobs stay in Jobs)
hidden = [c for c in companies if c['tier'] == 1 and c['portal']['status'] not in ('found', 'not found')]
companies_shown = [c for c in companies if c not in hidden]
counts = {'employers': len(companies), 'mnc': sum(1 for c in companies if c['type'] == 'mnc'), 'startup': sum(1 for c in companies if c['type'] == 'startup'), 'services': sum(1 for c in companies if c['type'] == 'services'), 'hiddenCompanies': len(hidden)}
n_ok = sum(1 for j in J if j['decision'] != 'filtered' or not j['reason'].startswith('Asks'))
read_total = sum(q['scanned'] or 0 for q in queries if q['source'] not in ('LinkedIn',)) + len((LI or {}).get('cards', {}))
# the search window is dynamic: from the last successful search (the checkpoint) to the start of this run
def when(iso): d = dt.datetime.fromisoformat(iso); return d.strftime('%d %b %Y, %I:%M %p').replace(' 0', ' ').lstrip('0')
_to = CP.get('run_started') or now.isoformat()
POSTED = (f"{when(CP['last_run'])} to {when(_to)} (since the last successful search)" if CP.get('last_run')
          else f"last {CP['preferences'].get('posted_within_hours', 72)} hours up to {when(_to)} (first run: no earlier successful search)")
data = {
    'run': {'started': (CP.get('run_started') or now.isoformat())[:16].replace('T', ' '), 'updated': now.strftime('%Y-%m-%d %H:%M'),
            'status': open(os.path.join(SP, 'run_status.txt')).read().strip() if os.path.exists(os.path.join(SP, 'run_status.txt')) else 'complete'},
    'criteria': {'City': CITY, 'Company type': 'All employers, in priority order: 1 big product MNCs, 2 startups, 3 service-based and mid-size', 'Posted': POSTED, 'Experience': f'{MIN_EXP}-{MAX_EXP} yrs (first stated requirement of {MAX_EXP} or less)',
                 'Pay': f"{PREF.get('salary_lpa_min', '?')}-{PREF.get('salary_lpa_max', '?')} LPA, rarely listed, so never used to drop a job",
                 'Matched by': 'Skills in the job description against your resume, not job title', 'Sources': 'LinkedIn, Naukri, company career sites', 'Resume': os.path.basename(lexicon.RESUME)},
    'funnel': [{'n': read_total, 'label': 'listings read across LinkedIn, Naukri and career sites'}, {'n': len(posts), 'label': f'postings in {CITY}, all employers'},
               {'n': len(J), 'label': 'unique jobs after matching across sources'}, {'n': sum(1 for j in J if not (j['decision'] == 'filtered' and j['reason'].startswith('Asks'))), 'label': 'within your experience range or not stated'},
               {'n': sum(1 for j in J if j['decision'] == 'shortlist'), 'label': 'shortlisted at 60% skill match or more'}],
    'queries': queries, 'companies': companies_shown, 'companiesHidden': [{'name': c['name'], 'type': c['type'], 'why': c['why']} for c in hidden], 'counts': counts, 'jobs': rows}
open(OUT + '.tmp', 'w', encoding='utf-8').write('window.DATA = ' + json.dumps(data, ensure_ascii=False, indent=1) + ';\n')
os.replace(OUT + '.tmp', OUT)   # atomic: the dashboard polls every 20 s and must never read a half-written file
print('wrote data.js', len(rows), 'jobs', len(companies), 'companies', len(queries), 'queries')
print(Counter(r['decision'] for r in rows))
