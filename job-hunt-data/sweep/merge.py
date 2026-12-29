import json, os, re, sys, glob, difflib, datetime as dt
SP = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SP)
from lexicon import score, exp_years, exp_ok, PRODUCT
from config import HOME, PREF, CITY, MAX_EXP, MIN_EXP

ING = os.environ.get('JH_INGEST') or os.path.join(SP, 'ingest')   # JH_INGEST lets a dry run use fixture data
load = lambda p: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
APPLIED = [(j['company'], j['title'], j.get('date_applied')) for j in load(os.path.join(HOME, 'db', 'jobs.json')) or [] if j.get('status') == 'applied']
def load_parts(name):
    """browser/*.js send part 0 (cards) as <name>.json and descriptions as <name>_1.json, <name>_2.json ..."""
    base = load(f'{ING}/{name}.json')
    if base is None: return None
    base.setdefault('jds', {})
    for p in sorted(glob.glob(f'{ING}/{name}_*.json')): base['jds'].update((load(p) or {}).get('jds') or {})
    return base
NK, LI = load_parts('naukri'), load_parts('linkedin')
CAR = load(os.environ.get('JH_CAREERS') or f'{SP}/careers3.json') or []
WD = [load(p) for p in sorted(glob.glob(f'{ING}/wd_*.json'))]

DENY = re.compile(r"\btcs\b|tata consultancy|infosys|wipro|\bhcl|tech mahindra|cognizant|capgemini|accenture|deloitte|\bey\b|ernst|pwc|kpmg|genpact|ltimindtree|\bltts\b|mphasis|hexaware|persistent|zensar|cyient|birlasoft|coforge|virtusa|epam|globallogic|ntt data|\bdxc\b|\batos\b|\bcgi\b|\bust\b|sonata|sutherland|concentrix|teleperformance|ttec|quess|insight global|randstad|adecco|manpower|teksystems|staffing|recruit|consult|outsourc|\bbpo\b|wells fargo|jpmorgan|goldman|morgan stanley|\bciti|hsbc|barclays|deutsche bank|state street|\bbny\b|franklin templeton|blackrock|hartford|\bmsd\b|amgen|medtronic|novartis|pfizer|merck|revvity|collins aerospace|nationsbenefits|fujitsu|talent|solutions|infotech|software services|\bhr\b", re.I)
# canonical product-MNC labels (first match wins)
CO = [('Google', r'google|alphabet'), ('Microsoft', r'microsoft'), ('Amazon', r'amazon|\baws\b'), ('Apple', r'\bapple\b'), ('Oracle', r'oracle'), ('Salesforce', r'salesforce'), ('Adobe', r'adobe'), ('NVIDIA', r'nvidia'), ('Qualcomm', r'qualcomm'), ('Intel', r'\bintel\b'), ('AMD', r'\bamd\b|advanced micro'), ('Micron', r'micron'), ('Cisco', r'cisco'), ('ServiceNow', r'servicenow'), ('Uber', r'\buber\b'), ('Visa', r'\bvisa\b'), ('Mastercard', r'mastercard'), ('PayPal', r'paypal'), ('Walmart', r'walmart'), ('Dell', r'\bdell\b'), ('HP', r'\bhp\b|hewlett|\bhpe\b'), ('Broadcom / VMware', r'broadcom|vmware'), ('Autodesk', r'autodesk'), ('Workday', r'workday'), ('SAP', r'\bsap\b'), ('IBM', r'\bibm\b'), ('Intuit', r'intuit'), ('eBay', r'ebay'), ('Expedia', r'expedia'), ('Atlassian', r'atlassian'), ('Zoom', r'\bzoom\b'), ('Okta', r'okta'), ('Twilio', r'twilio'), ('Splunk', r'splunk'), ('Palo Alto Networks', r'palo alto'), ('Pega', r'\bpega'), ('Verisk', r'verisk'), ('FactSet', r'factset'), ('S&P Global', r's&p global'), ('Thomson Reuters', r'thomson reuters'), ('LiveRamp', r'liveramp'), ('Demandbase', r'demandbase'), ('Backbase', r'backbase'), ('Blue Yonder', r'blue yonder|\bjda\b'), ('DAZN', r'dazn'), ('Cornerstone OnDemand', r'cornerstone'), ('Epicor', r'epicor'), ('Infor', r'\binfor\b'), ('Experian', r'experian'), ('Samsung', r'samsung'), ('Synopsys', r'synopsys'), ('Cadence', r'cadence'), ('Honeywell', r'honeywell'), ('Siemens', r'siemens'), ('Bosch', r'\bbosch\b'), ('Genesys', r'genesys'), ('SimCorp', r'simcorp'), ('Nutanix', r'nutanix'), ('NetApp', r'netapp'), ('Western Digital', r'western digital'), ('Marvell', r'marvell'), ('Texas Instruments', r'texas instruments'), ('Analog Devices', r'analog devices'), ('Zscaler', r'zscaler'), ('CrowdStrike', r'crowdstrike'), ('Snowflake', r'snowflake'), ('MongoDB', r'mongodb'), ('Stripe', r'stripe'), ('Sprinklr', r'sprinklr'), ('Freshworks', r'freshworks'), ('Ericsson', r'ericsson'), ('Nokia', r'nokia'), ('Electronic Arts', r'electronic arts|\bea\b'), ('Typeface', r'typeface'), ('Notion', r'\bnotion\b')]
CO_RX = [(l, re.compile(p, re.I)) for l, p in CO]
def canon(name):
    for l, r in CO_RX:
        if r.search(name or ''): return l
    return None
def is_mnc(name): return bool(PRODUCT.search(name or '')) and not DENY.search(name or '')
# Search priority, never a filter: 1 big product MNC, 2 startup, 3 service-based / mid-size / everything else.
# shortcut: startups are a known-name list plus ".ai" names; unknown startups land in tier 3 until added here.
STARTUP = re.compile(r"\b(?:darwinbox|zeta|swiggy|zomato|zepto|blinkit|flipkart|phonepe|razorpay|cred|meesho|groww|zerodha|paytm|ola|rapido|dunzo|urban company|nykaa|lenskart|unacademy|byju'?s?|vedantu|upgrad|physicswallah|sharechat|dream11|games24x7|mpl|innovaccer|postman|browserstack|chargebee|zoho|freshdesk|hasura|sarvam|krutrim|uniphore|yellow\.ai|haptik|observe\.ai|gupshup|leadsquared|keka|springworks|highradius|amagi|music tribe|apna|cars24|spinny|purplle|pharmeasy|1mg|practo|healthifyme|mindtickle|whatfix|moengage|clevertap|webengage|netcore|exotel|signzy|perfios|m2p|juspay|setu|open financial|jupiter|fi money|slice|uni cards|instamojo|cashfree|pine labs|bharatpe|mobikwik|policybazaar|acko|digit insurance|ripplehire|skit\.ai|rephrase|giga ?ml|neysa)\b|\.ai\b", re.I)
def tier(name):
    n = name or ''
    if canon(n) or (PRODUCT.search(n) and not DENY.search(n)): return 1
    return 2 if STARTUP.search(n) and not DENY.search(n) else 3
TIER = {1: 'Product MNC', 2: 'Startup', 3: 'Service / mid-size'}
norm = lambda t: re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', (t or '').lower())).strip()
# your city, or remote within India; checkpoint preferences.location_regex sets it, JH_LOC overrides for a one-off city search
HYD = re.compile(os.environ.get('JH_LOC') or PREF.get('location_regex') or re.escape(CITY) + r'|remote|work from home|\bwfh\b|pan india|anywhere in india|^india$', re.I)

# ---------------- collect postings ----------------
posts = []   # {src, co, title, loc, posted, url, text, expcard}
if LI:
    for i, c in LI['cards'].items():
        j = (LI.get('jds') or {}).get(i) or {}
        posts.append({'src': 'linkedin', 'co': c['co'], 'title': c['title'], 'loc': c.get('loc') or '', 'posted': j.get('posted') or '', 'url': f'https://www.linkedin.com/jobs/view/{i}/', 'text': j.get('text') or '', 'applied': bool(c.get('applied')), 'id': i})
if NK:
    for c in NK['cards']:
        j = (NK.get('jds') or {}).get(c['id']) or {}
        posts.append({'src': 'naukri', 'co': c['co'], 'title': c['title'], 'loc': c.get('loc') or '', 'posted': c.get('posted') or '', 'url': c.get('href'), 'text': (j.get('jd') or '') + ' ' + ' '.join(j.get('keys') or []) + ' ' + ' '.join(c.get('tags') or []), 'expcard': c.get('exp'), 'sal': c.get('sal'), 'id': c['id'], 'tags_only': not j.get('jd')})
portal_status = {}   # canon company -> (status, note, scanned, url)
for r in CAR:
    lab = canon(r['company']) or r['company']
    portal_status[lab] = (r['status'] if r['status'] == 'ok' else 'failed', r['status'] if r['status'] != 'ok' else f"searched, {r['scanned']} listings read", r['scanned'], r.get('source'))
    for j in r['jobs']:
        if 'error' in j:   # detail fetch failed (429 / timeout): keep it unread so it lands in Pending, not lost
            posts.append({'src': 'portal', 'co': r['company'], 'title': j['title'], 'loc': '', 'posted': '', 'url': j.get('url') or r.get('source'), 'text': '', 'id': j.get('id')}); continue
        posts.append({'src': 'portal', 'co': r['company'], 'title': j['title'], 'loc': j.get('loc') or '', 'posted': str(j.get('posted') or ''), 'url': j.get('url'), 'text': j.get('text', ''), 'pre': None if j.get('text') else j, 'id': j.get('id')})
for w in WD:
    if not w: continue
    lab = canon(w['company']) or w['company']
    bad = w.get('status', 'ok') != 'ok' or (str(w.get('note', '')).startswith('no city filter') and not w.get('jobs') and w.get('scanned', 0) <= 40)
    portal_status[lab] = ('failed' if bad else 'ok', (w.get('status') if w.get('status', 'ok') != 'ok' else f'listing not trustworthy for {CITY}') if bad else f"searched, {w.get('scanned', 0)} listings read", w.get('scanned', 0), w.get('host'))
    for j in w.get('jobs', []):
        posts.append({'src': 'portal', 'co': w['company'], 'title': j['title'], 'loc': j.get('loc') or '', 'posted': str(j.get('posted') or ''), 'url': j.get('url'), 'text': j.get('text') or '', 'id': j.get('id')})

# ---------------- group the same job across sources ----------------
groups = []
for p in posts:
    lab = canon(p['co']) or p['co']
    p['label'] = lab; p['n'] = norm(p['title'])
    for g in groups:
        if g['label'] == lab and (g['n'] == p['n'] or difflib.SequenceMatcher(None, g['n'], p['n']).ratio() >= 0.92) \
                and not any(q['src'] == p['src'] and q['id'] != p['id'] for q in g['posts']):
            g['posts'].append(p); break
    else:
        groups.append({'label': lab, 'n': p['n'], 'posts': [p]})

SEN = re.compile(r'^(senior|sr\b|principal|staff|lead|director|head|vp|vice president|distinguished|fellow|chief)\b|\b(manager|director|principal|distinguished|architect|technical leader|head of)\b', re.I)
FUNC = re.compile(r'manager|director|account (?:exec|manager)|sales|recruit|\bhr\b|human resources|finance|legal|trainer|technician|\behs\b|marketing|customer success|program manager|product manager|consultant|specialist(?!.*engineer)|case mgr|associate$|quality associate|analyst', re.I)

def posted_hours(s):
    s = (s or '').lower()
    m = re.search(r'(\d+)\s*(minute|hour|day|week)', s)
    if m: return int(m.group(1)) * {'minute': 1/60, 'hour': 1, 'day': 24, 'week': 168}[m.group(2)]
    if 'few hours' in s or 'just now' in s or 'today' in s: return 3
    if 'yesterday' in s: return 30
    m = re.search(r'(\d{4}-\d{2}-\d{2})', s)
    if m: return max(0, (dt.datetime.now() - dt.datetime.strptime(m.group(1), '%Y-%m-%d')).total_seconds() / 3600)
    for f in ('%B %d, %Y',):
        try: return max(0, (dt.datetime.now() - dt.datetime.strptime(s.title(), f)).total_seconds() / 3600)
        except Exception: pass
    return None

def fmt_exp(ex):
    if not ex: return None
    lo, hi = min(ex, key=lambda e: e[0]); return f'{lo}+ yrs' if hi is None else f'{lo}-{hi} yrs'

jobs = []
for g in groups:
    ps = g['posts']
    if not any(HYD.search(p['loc'] or '') or p['src'] == 'portal' for p in ps):   # portal feeds were already filtered to your city
        continue
    best = max(ps, key=lambda p: len(p['text']))
    pre = next((p['pre'] for p in ps if p.get('pre')), None)
    if pre:   # portal job scored upstream with the same lexicon
        sc = {k: pre.get(k) for k in ('n', 'pct', 'exactPct', 'have', 'gaps', 'related')}; exlist = [tuple(e) for e in pre.get('exp') or []]
    else:
        text = ' '.join(p['text'] for p in ps)
        sc = score(text); exlist = exp_years(' '.join(p['text'] for p in ps if p['src'] != 'naukri') or text)
    nk = next((p for p in ps if p['src'] == 'naukri' and p.get('expcard')), None)
    expcard = None
    if nk:
        m = re.match(r'(\d+)\s*-\s*(\d+)', nk['expcard']);
        if m: expcard = [(int(m.group(1)), int(m.group(2)))]
    ex = expcard or exlist
    first = min(ex, key=lambda e: e[0]) if ex else None
    ok = exp_ok([first] if first else [])
    hrs = [h for h in (posted_hours(p['posted']) for p in ps) if h is not None]
    pct, n = sc['pct'], sc['n']
    if n < 5: pct = None          # too few recognisable skills for a meaningful percentage
    title = max((p['title'] for p in ps), key=len)
    applied = any(p.get('applied') for p in ps)
    tracked = next(((d,) for c, t, d in APPLIED if (canon(c) or c).lower() == g['label'].lower() and difflib.SequenceMatcher(None, norm(t), norm(title)).ratio() >= 0.85), None)
    read = any(len(p['text']) > 300 and not (p['src'] == 'naukri' and p.get('tags_only')) for p in ps)
    strong = pct is not None and pct >= 60
    if applied or tracked: dec, why = 'applied', ('Your tracker shows you applied' + (f' on {tracked[0]}.' if tracked[0] else '.')) if tracked else 'LinkedIn shows you already applied.'
    elif re.search(r'\bintern(ship)?\b|apprentice|early career|new grad|graduate (?:program|engineer)|campus', title, re.I): dec, why = 'filtered', 'Internship or graduate programme; a dealbreaker in your profile.'
    elif ok is False: dec, why = 'filtered', f'Asks {fmt_exp(ex)}; your target is {MIN_EXP}-{MAX_EXP} yrs.'
    elif FUNC.search(title) and not re.search(r'engineer|developer|scientist|architect|sde|swe', title, re.I):
        dec, why = ('pending', f'Title looks non-engineering, but {pct}% of the JD skills match; read it yourself.') if strong else ('filtered', 'Non-engineering function; resume skills do not apply.')
    elif re.search(r'\b(principal|staff|distinguished|head of|vp|vice president|fellow|chief|lead|technical leader|director|smts|lmts|pmts)\b', title, re.I):
        dec, why = ('pending', f'Lead-level title, but {pct}% of the JD skills match; check the experience asked.') if strong else ('filtered', f'Lead or principal-level title; beyond a {MIN_EXP}-{MAX_EXP} yr role.')
    elif not read: dec, why = 'pending', 'Description not read yet' + (f'; tags alone suggest {pct}% skill match.' if pct is not None else ', so no skill score.')
    elif pct is None: dec, why = 'pending', 'Description lists too few technical skills to score; read it yourself.'
    elif pct >= 60 and n >= 8: dec, why = 'shortlist', f'{pct}% of the {n} skills in the JD are on your resume' + ('' if ok else '; experience not stated in the posting') + '.'
    elif pct >= 60: dec, why = 'shortlist', f'{pct}% of the {n} skills in the JD are on your resume (a short skill list, so check the description).'
    elif pct >= 45: dec, why = 'pending', f'Near miss: {pct}% skill match across {n} JD skills; worth a look.'
    else: dec, why = 'filtered', f'Low skill match: {pct}% of {n} JD skills.'
    walkin = any(re.search(r'\bwalk[\s-]?in\b', p['title'] + ' ' + p['text'][:1500], re.I) for p in ps)
    if walkin and dec != 'filtered': why += ' Walk-in drive: check the date and venue in the posting.'
    def st(src):
        if any(p['src'] == src for p in ps):
            p = next(p for p in ps if p['src'] == src); return {'status': 'found', 'url': p['url']}
        return None
    jobs.append({'company': g['label'], 'tier': tier(g['label']), 'title': title, 'location': best['loc'] or CITY, 'posted': min(hrs) if hrs else None,
                 'posted_txt': next((p['posted'] for p in ps if p['posted']), ''), 'exp': fmt_exp(ex) or 'not stated', 'score': pct, 'matchN': n, 'exactPct': sc['exactPct'],
                 'have': sc['have'], 'gaps': sc['gaps'], 'related': sc.get('related') or [], 'decision': dec, 'reason': why, 'sal': (nk or {}).get('sal') if nk else None,
                 'src': {s: st(s) for s in ('linkedin', 'naukri', 'portal')}, 'nposts': len(ps), 'walkin': walkin})

if __name__ == '__main__':
    for n, t in [('Google India', 1), ('Razorpay', 2), ('Yellow.ai', 2), ('Infosys', 3), ('Laurus Labs', 3), ('Motorola Solutions', 3)]: assert tier(n) == t, n
    print('posts', len(posts), 'groups', len(groups), 'jobs', len(jobs))
    from collections import Counter
    print(Counter(j['decision'] for j in jobs))
    for j in sorted(jobs, key=lambda j: (j['tier'], -(j['score'] or -1)))[:25]:
        print(f"T{j['tier']} {j['score']!s:>4} {j['company'][:14]:<14} {j['title'][:44]:<44} {j['exp']:<10} {j['decision']:<14} src={''.join(k[0] if v else '-' for k, v in j['src'].items())}")
