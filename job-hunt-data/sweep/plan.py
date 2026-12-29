"""Print everything one search run needs: the checkpoint window, the browser config line, and the career sites to read.

    python plan.py            # show the plan (doesn't touch the checkpoint)
    python plan.py --js       # print only the `window.__JH_CFG = ...` line to paste before browser/*.js

The window comes from the single checkpoint (last successful search start, see checkpoint.py);
company tiers come from merge.py, so the browser and the scoring use the same lists."""
import json, os, sys, urllib.parse
SP = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SP)
os.environ.setdefault('JH_INGEST', os.path.join(SP, 'ingest'))
import merge, careers

CK = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'job-hunt', 'scripts')
sys.path.insert(0, CK); import checkpoint

# guardrail: only titles that can't fit the profile are skipped before reading the description; everything else is read
# a function word alone doesn't skip an engineering title ("Marketing Automation Engineer" is read); a level word always does
SKIP_FUNC = (r"\b(sales|business development|recruit\w*|talent acquisition|\bhr\b|human resources|payroll|account(?:ant|ing)|finance|legal|marketing|"
             r"customer (?:success|support|service)|telecaller|voice process|bpo|nurse|pharmacist|doctor|technician|driver|teacher|faculty)\b")
SKIP_LEVEL = r"\b(principal|staff engineer|distinguished|director|vice president|\bvp\b|head of|chief|architect|(?:engineering|product|program|project|delivery) manager)\b"
ENG_TITLE = r"engineer|developer|scientist|programmer|\bsde\b|\bswe\b"
SKIP_TITLE = f"{SKIP_LEVEL}|^(?!.*(?:{ENG_TITLE})).*{SKIP_FUNC}"   # one regex for the browser: level word, or function word in a non-engineering title
LOW_TITLE = r"\b(senior|sr\.?|lead|iii|iv)\b"   # read last: often 5+ yrs, but some ask 3


def config(cp):
    w = checkpoint.window(cp)
    p = cp['preferences']
    kws = list(dict.fromkeys(p.get('designations', []) + p.get('skill_keywords', []) + p.get('walkin_keywords', [])))
    days = w['naukri_jobAge']
    jobage = next(v for v in (1, 3, 7, 15, 30) if v >= days)   # Naukri's URL filter only takes these; each card is re-checked against freshDays
    city = p.get('city', 'Hyderabad')
    nk = p.get('naukri_locs') or [[city.lower().replace(' ', '-'), urllib.parse.quote(city.lower())]]   # [url slug, l param] per Naukri location
    return {'tpr': w['linkedin_f_TPR'], 'jobAge': jobage, 'freshDays': days, 'hours': w['hours_since_last_run'], 'geoId': p.get('linkedin_geo_id', '105556991'), 'city': city, 'nkLocs': nk,
            'cos': [label for label, _ in merge.CO], 'kws': kws,
            'tier1': merge.PRODUCT.pattern + '|' + '|'.join(p for _, p in merge.CO), 'tier2': merge.STARTUP.pattern, 'services': merge.DENY.pattern,
            'skipTitle': SKIP_TITLE, 'lowTitle': LOW_TITLE}


if __name__ == '__main__':
    cp = checkpoint.load(); cfg = config(cp)
    line = 'window.__JH_CFG = ' + json.dumps(cfg) + ';'
    if '--js' in sys.argv: print(line); sys.exit()
    w = checkpoint.window(cp)
    print(f"searching postings from {w['from']} (last successful search{'' if cp.get('last_run') else ': none yet, so the preferred ' + str(cfg['hours']) + ' h'}) to now, {w['to']}")
    print(f"site filters: {cfg['hours']} h{' incl. a 2 h overlap' if cp.get('last_run') else ''} (LinkedIn f_TPR={cfg['tpr']}, Naukri jobAge={cfg['jobAge']}, fresh <= {cfg['freshDays']} days)")
    print(f"{len(cfg['cos'])} priority-1 company queries, {len(cfg['kws'])} designation/skill queries: {', '.join(cfg['kws'])}")
    print(f"Python career feeds: set JH_WINDOW_HOURS={cfg['hours']} then run careers.py (Amazon, Microsoft, Apple, Oracle + Workday attempts)")
    print('Workday sites to read in the browser with browser/workday.js (Python gets 429):')
    for name, host, tenant, site in careers.WD: print(f'  {name:<22} https://{host}/{site}')
    print('\nPaste before browser/linkedin.js and browser/naukri.js:\n' + line[:300] + ' ...  (python plan.py --js for the full line)')
