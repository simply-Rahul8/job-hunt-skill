import json, sys, re, html, time, http.cookiejar, urllib.request, urllib.parse, urllib.error, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lexicon import score, exp_years, exp_ok
from config import PREF, CITY, CITY_FULL
# Apple filters by its own location code; only Hyderabad's is known, set preferences.apple_location for another city
APPLE_LOC = PREF.get('apple_location') or ('postLocation-HYC' if CITY.lower() == 'hyderabad' else None)

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36', 'Accept': 'application/json, text/html;q=0.8'}
NOW = dt.datetime.now()
WINDOW = dt.timedelta(hours=float(os.environ.get('JH_WINDOW_HOURS', 72)) + 4)   # checkpoint window (plan.py prints it) plus a margin for time zones
strip = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html.unescape(re.sub(r'</(p|li|div|br|h\d)>', '\n', h or ''))))

def http_call(url, body=None, headers=None, method=None, opener=None, timeout=25):
    h = dict(UA); h.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    if body is not None: h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=data, headers=h, method=method or ('POST' if data else 'GET'))
    for attempt in range(5):
        try:
            time.sleep(0.8)
            with (opener.open if opener else urllib.request.urlopen)(req, timeout=timeout) as r:
                return r.read().decode('utf-8', 'replace'), r.headers
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4: raise
            time.sleep(4 * (attempt + 1))

def jget(url, **kw):
    t, h = http_call(url, **kw); return json.loads(t)

def parse_date(s):
    s = (s or '').strip()
    for f in ('%B %d, %Y', '%Y-%m-%d', '%b %d, %Y'):
        try: return dt.datetime.strptime(s[:len(dt.datetime.now().strftime(f)) + 2].strip().rstrip('T'), f)
        except Exception: pass
    m = re.match(r'(\d{4}-\d{2}-\d{2})', s)
    return dt.datetime.strptime(m.group(1), '%Y-%m-%d') if m else None

def fresh_date(d):
    return d is not None and (NOW - d) <= WINDOW + dt.timedelta(hours=24)  # date-only values: allow one extra day

def make(company, title, loc, posted, url, jid, text):
    sc = score(text); ex = exp_years(text)
    return {'company': company, 'title': title, 'loc': loc, 'posted': posted, 'url': url, 'id': str(jid), 'exp': ex[:2], 'text_len': len(text), 'text': text[:6000], **sc}

# ---------- Workday ----------
def wd_find_loc(facets, out, param=None):
    for f in facets or []:
        p = f.get('facetParameter', param)
        if 'descriptor' in f and 'id' in f and CITY.lower() in f['descriptor'].lower(): out.append((param, f['id']))
        for key in ('values', 'facets'):
            if f.get(key): wd_find_loc(f[key], out, f.get('facetParameter', param))

def workday(name, host, tenant, site):
    base = f'https://{host}/wday/cxs/{tenant}/{site}'
    st = {'company': name, 'source': f'{host}/{site}', 'scanned': 0, 'fresh': 0, 'status': 'ok', 'jobs': []}
    try:
        r = jget(base + '/jobs', body={'appliedFacets': {}, 'limit': 1, 'offset': 0, 'searchText': ''})
        locs = []; wd_find_loc(r.get('facets'), locs)
        applied = {}; text = ''
        if locs:
            for p, i in locs: applied.setdefault(p, []).append(i)
        else: text = CITY
        off, fresh = 0, []
        while off < 300:
            r = jget(base + '/jobs', body={'appliedFacets': applied, 'limit': 20, 'offset': off, 'searchText': text})
            jp = r.get('jobPostings') or []
            if not jp: break
            for j in jp:
                st['scanned'] += 1
                po = j.get('postedOn', ''); m = re.search(r'(\d+)\+? Days? Ago', po, re.I)
                in_window = bool(re.search(r'Today|Yesterday', po, re.I)) or bool(m and '+' not in po and int(m.group(1)) * 24 <= WINDOW.total_seconds() / 3600)
                if in_window and re.search(re.escape(CITY) + '|locations', j.get('locationsText', ''), re.I):
                    fresh.append(j)
            off += 20
            if off >= r.get('total', 0): break
        for j in fresh:
            try:
                d = jget(base + j['externalPath'])['jobPostingInfo']
                locs_all = ' '.join([d.get('location', '')] + (d.get('additionalLocations') or []))
                if CITY.lower() not in locs_all.lower(): continue
                t = strip(d.get('jobDescription', ''))
                st['jobs'].append(make(name, d['title'], locs_all[:60], d.get('startDate'), d.get('externalUrl'), d.get('jobReqId'), t))
            except Exception as e:
                st['jobs'].append({'company': name, 'title': j['title'], 'id': j.get('externalPath'), 'url': f"https://{host}/{site}{j.get('externalPath', '')}", 'error': str(e)[:80]})
        st['fresh'] = len(st['jobs'])
    except Exception as e:
        st['status'] = 'failed: ' + str(e)[:90]
    return st

# ---------- Amazon ----------
def amazon():
    st = {'company': 'Amazon', 'source': 'amazon.jobs', 'scanned': 0, 'fresh': 0, 'status': 'ok', 'jobs': []}
    try:
        off = 0
        while off < 600:
            r = jget(f'https://www.amazon.jobs/en/search.json?base_query=&loc_query={urllib.parse.quote_plus(CITY_FULL)}&sort=recent&result_limit=100&offset={off}')
            js = r.get('jobs') or []
            if not js: break
            stop = False
            for j in js:
                st['scanned'] += 1
                d = parse_date(j.get('posted_date'))
                if d and (NOW - d) > WINDOW + dt.timedelta(hours=24): stop = True; continue
                if CITY.lower() not in (j.get('normalized_location') or j.get('location') or '').lower(): continue
                t = strip(' '.join([j.get('description', ''), j.get('basic_qualifications', ''), j.get('preferred_qualifications', '')]))
                x = make('Amazon', j['title'], j.get('normalized_location', ''), j.get('posted_date'), 'https://www.amazon.jobs' + j.get('job_path', ''), j.get('id_icims'), t)
                x['exp'] = exp_years(strip(j.get('basic_qualifications', '')))[:2]
                st['jobs'].append(x)
            off += 100
            if stop: break
        st['fresh'] = len(st['jobs'])
    except Exception as e:
        st['status'] = 'failed: ' + str(e)[:90]
    return st

# ---------- Eightfold PCSX (Microsoft) ----------
def eightfold(name, host, domain):
    st = {'company': name, 'source': host, 'scanned': 0, 'fresh': 0, 'status': 'ok', 'jobs': []}
    try:
        start = 0
        while start < 200:
            q = urllib.parse.urlencode({'domain': domain, 'query': '', 'location': CITY_FULL, 'start': start, 'sort_by': 'timestamp', 'filter_include_remote': 0})
            r = jget(f'https://{host}/api/pcsx/search?{q}', headers={'Referer': f'https://{host}/careers'})
            pos = (r.get('data') or {}).get('positions') or []
            if not pos: break
            stop = False
            for p in pos:
                st['scanned'] += 1
                ts = p.get('postedTs')
                if ts and (NOW - dt.datetime.fromtimestamp(ts)) > WINDOW: stop = True; continue
                try:
                    q2 = urllib.parse.urlencode({'position_id': p['id'], 'domain': domain, 'hl': 'en'})
                    d = jget(f'https://{host}/api/pcsx/position_details?{q2}', headers={'Referer': f'https://{host}/careers'})['data']
                    t = strip(d.get('jobDescription', ''))
                    st['jobs'].append(make(name, p['name'], ', '.join(p.get('locations') or [])[:60], dt.datetime.fromtimestamp(ts).strftime('%Y-%m-%d') if ts else '', d.get('publicUrl') or f'https://{host}/careers/job/{p["id"]}', p.get('displayJobId') or p['id'], t))
                except Exception as e:
                    st['jobs'].append({'company': name, 'title': p['name'], 'id': p['id'], 'error': str(e)[:80]})
            start += len(pos)
            if stop: break
        st['fresh'] = len(st['jobs'])
    except Exception as e:
        st['status'] = 'failed: ' + str(e)[:90]
    return st

# ---------- Oracle HCM ----------
def oracle(name, host, site):
    st = {'company': name, 'source': host, 'scanned': 0, 'fresh': 0, 'status': 'ok', 'jobs': []}
    try:
        fin = f'findReqs;siteNumber={site},facetsList=LOCATIONS,limit=50,sortBy=POSTING_DATES_DESC,keyword={CITY}'
        q = urllib.parse.urlencode({'onlyData': 'true', 'expand': 'requisitionList.secondaryLocations', 'finder': fin})
        r = jget(f'https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?{q}')
        for item in r.get('items', []):
            for p in item.get('requisitionList', []):
                st['scanned'] += 1
                d = parse_date(p.get('PostedDate'))
                if not fresh_date(d) or CITY.lower() not in (p.get('PrimaryLocation', '') + str(p.get('secondaryLocations'))).lower(): continue
                jid = p['Id']
                try:
                    q2 = urllib.parse.urlencode({'onlyData': 'true', 'finder': f'ById;Id="{jid}",siteNumber={site}'})
                    dd = jget(f'https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?{q2}')['items'][0]
                    t = strip(' '.join([dd.get('ExternalDescriptionStr', ''), dd.get('ExternalQualificationsStr', ''), dd.get('ExternalResponsibilitiesStr', '')]))
                except Exception:
                    t = p.get('Title', '')
                st['jobs'].append(make(name, p['Title'], p.get('PrimaryLocation', ''), p.get('PostedDate'), f'https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{jid}', jid, t))
        st['fresh'] = len(st['jobs'])
    except Exception as e:
        st['status'] = 'failed: ' + str(e)[:90]
    return st

# ---------- Apple (listing only) ----------
def apple():
    st = {'company': 'Apple', 'source': 'jobs.apple.com', 'scanned': 0, 'fresh': 0, 'status': 'ok', 'jobs': []}
    if not APPLE_LOC: return {**st, 'status': f'skipped: no preferences.apple_location for {CITY}'}
    try:
        cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        _, h = http_call('https://jobs.apple.com/api/v1/CSRFToken', opener=op, headers={'Referer': 'https://jobs.apple.com/en-in/search'})
        tok = h.get('x-apple-csrf-token')
        for page in (1, 2, 3):
            body = {'query': '', 'filters': {'locations': [APPLE_LOC]}, 'page': page, 'locale': 'en-in', 'sort': 'newest', 'format': {'longDate': 'MMMM D, YYYY', 'mediumDate': 'MMM D, YYYY'}}
            t, _ = http_call('https://jobs.apple.com/api/v1/search', body=body, opener=op, headers={'x-apple-csrf-token': tok, 'Referer': 'https://jobs.apple.com/en-in/search', 'Accept': 'application/json'})
            res = (json.loads(t).get('res') or {}).get('searchResults') or []
            if not res: break
            for j in res:
                st['scanned'] += 1
                d = parse_date(j.get('postDateInGMT') or j.get('postingDate'))
                if not fresh_date(d): continue
                txt = (j.get('jobSummary') or '') + ' ' + (j.get('postingTitle') or '')
                x = make('Apple', j.get('postingTitle'), CITY, (j.get('postDateInGMT') or '')[:10], 'https://jobs.apple.com/en-in/details/' + str(j.get('positionId')), j.get('positionId'), txt)
                x['listing_only'] = True; st['jobs'].append(x)
        st['fresh'] = len(st['jobs'])
    except Exception as e:
        st['status'] = 'failed: ' + str(e)[:90]
    return st

WD = [
    ('Salesforce', 'salesforce.wd12.myworkdayjobs.com', 'salesforce', 'External_Career_Site'),
    ('NVIDIA', 'nvidia.wd5.myworkdayjobs.com', 'nvidia', 'NVIDIAExternalCareerSite'),
    ('Micron', 'micron.wd1.myworkdayjobs.com', 'micron', 'External'),
    ('S&P Global', 'spgi.wd5.myworkdayjobs.com', 'spgi', 'SPGI_Careers'),
    ('Blue Yonder', 'jda.wd5.myworkdayjobs.com', 'jda', 'JDA_Careers'),
    ('Adobe', 'adobe.wd5.myworkdayjobs.com', 'adobe', 'external_experienced'),
    ('Intel', 'intel.wd1.myworkdayjobs.com', 'intel', 'External'),
    ('Qualcomm', 'qualcomm.wd12.myworkdayjobs.com', 'qualcomm', 'External'),
    ('AMD', 'amd.wd1.myworkdayjobs.com', 'amd', 'external'),
    ('Dell', 'dell.wd1.myworkdayjobs.com', 'dell', 'External'),
    ('HP', 'hp.wd5.myworkdayjobs.com', 'hp', 'ExternalCareerSite'),
    ('Broadcom (VMware)', 'broadcom.wd1.myworkdayjobs.com', 'broadcom', 'External_Career'),
    ('Autodesk', 'autodesk.wd1.myworkdayjobs.com', 'autodesk', 'Ext'),
    ('Workday', 'workday.wd5.myworkdayjobs.com', 'workday', 'Workday'),
    ('Mastercard', 'mastercard.wd1.myworkdayjobs.com', 'mastercard', 'CorporateCareers'),
    ('Thomson Reuters', 'thomsonreuters.wd5.myworkdayjobs.com', 'thomsonreuters', 'External_Career_Site'),
    ('Electronic Arts', 'ea.wd1.myworkdayjobs.com', 'ea', 'EA'),
    ('Analog Devices', 'analogdevices.wd1.myworkdayjobs.com', 'analogdevices', 'External'),
    ('Cadence', 'cadence.wd1.myworkdayjobs.com', 'cadence', 'External_Careers'),
    ('Nutanix', 'nutanix.wd1.myworkdayjobs.com', 'nutanix', 'Careers'),
    ('Western Digital', 'wd.wd1.myworkdayjobs.com', 'wd', 'WDGJobs'),
    ('Marvell', 'marvell.wd1.myworkdayjobs.com', 'marvell', 'MarvellCareers'),
    ('CrowdStrike', 'crowdstrike.wd5.myworkdayjobs.com', 'crowdstrike', 'crowdstrikecareers'),
    ('Ansys', 'ansys.wd1.myworkdayjobs.com', 'ansys', 'ansys'),
    ('MathWorks', 'mathworks.wd1.myworkdayjobs.com', 'mathworks', 'MathWorks_Careers'),
    ('Experian', 'experian.wd5.myworkdayjobs.com', 'experian', 'Experian'),
    ('PayPal', 'paypal.wd1.myworkdayjobs.com', 'paypal', 'jobs'),
    ('FactSet', 'factset.wd108.myworkdayjobs.com', 'factset', 'FactSetCareers'),
    ('Verisk', 'verisk.wd1.myworkdayjobs.com', 'verisk', 'Verisk_Careers'),
]

if __name__ == '__main__':
    tasks = [lambda: amazon(), lambda: eightfold('Microsoft', 'apply.careers.microsoft.com', 'microsoft.com'), lambda: apple(),
             lambda: oracle('Oracle', 'eeho.fa.us2.oraclecloud.com', 'CX_45001')]
    if '--workday' in sys.argv: tasks += [(lambda a=a: workday(*a)) for a in WD]   # usually HTTP 429 from Python: read Workday with browser/workday.js instead
    with ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda f: f(), tasks))
    json.dump(results, open(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'careers3.json'), 'w'), indent=1, default=str)
    for r in results:
        print(f"{r['company']:<20} {r['status'][:70]:<72} scanned={r['scanned']:<4} fresh={len(r['jobs'])}")
