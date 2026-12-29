// Workday career-site reader. Python gets HTTP 429 from Workday, so this runs inside the company's own career site.
// For each Workday company in plan.py's list: open https://<host>/<site> in the tab, paste the __JH_CFG line and this file,
// then: await __wd('<Company>')   -> reads every posting in your city (CFG.city) inside the checkpoint window and hands it to the receiver.
window.__JH_CFG = window.__JH_CFG || JSON.parse(localStorage.getItem('__jh_cfg') || 'null');
window.__wd = async CO => {
  const CITY = new RegExp((window.__JH_CFG || {}).city || 'hyderabad', 'i');
  const days = (window.__JH_CFG || {}).freshDays || (window.__JH_CFG || {}).jobAge || 3;
  const inWindow = po => /Today|Yesterday/i.test(po) || (+((po.match(/(\d+)\+? Days? Ago/i) || [])[1] || 999) <= days && !/\+/.test(po));
  let st = 'ok', jobs = [], scanned = 0, note = '';
  try {
    const parts = location.pathname.split('/').filter(s => s && !/^[a-z]{2}-[A-Z]{2}$/.test(s)), site = parts[0], t = location.hostname.split('.')[0], b = '/wday/cxs/' + t + '/' + site;
    const post = o => fetch(b + '/jobs', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(o) }).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
    let r = await post({ appliedFacets: {}, limit: 1, offset: 0, searchText: '' });
    const locs = []; (function w(fs, p) { for (const f of fs || []) { if (f.descriptor && f.id && CITY.test(f.descriptor)) locs.push([p, f.id]); if (f.values) w(f.values, f.facetParameter || p); } })(r.facets, null);
    const ap = {}; locs.forEach(([p, i]) => (ap[p] = ap[p] || []).push(i));
    const fresh = []; let off = 0, total = 1, old = 0;
    while (off < total && off < (locs.length ? 400 : 800)) {
      r = await post({ appliedFacets: ap, limit: 20, offset: off, searchText: '' }); total = r.total || 0; const jp = r.jobPostings || []; if (!jp.length) break;
      for (const j of jp) { scanned++; const po = j.postedOn || ''; if (inWindow(po)) { old = 0; if (CITY.test(j.locationsText || '') || /location/i.test(j.locationsText || '')) fresh.push(j); } else old++; }
      off += 20; if (!locs.length && old >= 25) break;
    }
    if (!locs.length) note = 'no city filter; read newest postings and kept ' + CITY.source + ' ones';
    for (const j of fresh) { try { const d = (await fetch(b + j.externalPath, { headers: { Accept: 'application/json' } }).then(r => r.json())).jobPostingInfo, la = [d.location, ...(d.additionalLocations || [])].join(' ');
      if (!CITY.test(la)) continue; const e = document.createElement('div'); e.innerHTML = d.jobDescription || '';
      jobs.push({ title: d.title, loc: la.slice(0, 80), posted: d.startDate, id: d.jobReqId, url: d.externalUrl, text: (e.innerText || '').slice(0, 5000) }); } catch (e) {} }
  } catch (e) { st = 'failed: ' + String(e.message || e).slice(0, 80); }
  const p = { name: 'wd_' + CO.replace(/[^A-Za-z0-9]/g, ''), company: CO, host: location.host, site: location.pathname.split('/').filter(s => s && !/^[a-z]{2}-[A-Z]{2}$/.test(s))[0], scanned, status: st, note, jobs };
  setTimeout(() => { location.href = 'http://127.0.0.1:8767/ingest?name=' + p.name + '&d=' + encodeURIComponent(JSON.stringify(p)); }, 150);
  return CO + ': ' + st + ' scanned=' + scanned + ' fresh=' + jobs.length + (note ? ' (' + note + ')' : '');
};
'workday reader ready';
