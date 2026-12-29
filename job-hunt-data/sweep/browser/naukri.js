// Naukri sweep library. Run on https://www.naukri.com/ in a FOREGROUND tab (no sign-in needed).
// 1. paste the `window.__JH_CFG = ...` line from `python sweep/plan.py`, then this whole file.
// 2. await __N.collect()   until pending is 0 (24 pages per call; MNC names first, then designations / skills; all employers kept)
// 3. await __N.runJDs()    until it returns left: 0 (25 descriptions per call)
// 4. __N.send(0), __N.send(1), ... until it returns done: true
// After a reload: new Function(localStorage.getItem('__jh_lib_nk'))()
function lib() {
const CFG = window.__JH_CFG || JSON.parse(localStorage.getItem('__jh_cfg') || 'null');
if (!CFG) throw new Error('paste the __JH_CFG line from plan.py first');
localStorage.setItem('__jh_cfg', JSON.stringify(CFG));
const T1 = new RegExp(CFG.tier1, 'i'), T2 = new RegExp(CFG.tier2, 'i'), SVC = new RegExp(CFG.services, 'i');
const SKIP = new RegExp(CFG.skipTitle, 'i'), LOW = new RegExp(CFG.lowTitle, 'i');
const tier = co => (T1.test(co || '') && !SVC.test(co || '')) ? 1 : (T2.test(co || '') && !SVC.test(co || '')) ? 2 : 3;
let ls = {}; try { ls = JSON.parse(localStorage.getItem('__jh_nk') || '{}'); } catch (e) {}
const N = window.__N = { CFG, tier, cards: ls.cards || {}, jds: ls.jds || {}, doneQ: ls.doneQ || [], next: ls.next || [], capped: ls.capped || [], errs: [], status: 'idle' };
const sleep = ms => new Promise(r => setTimeout(r, ms)); N.sleep = sleep;
const save = () => { try { localStorage.setItem('__jh_nk', JSON.stringify({ cards: N.cards, jds: N.jds, doneQ: N.doneQ, next: N.next, capped: N.capped })); } catch (e) { N.errs.push('localStorage full: send() what you have, then continue'); } };
N.reset = () => { localStorage.removeItem('__jh_nk'); N.cards = {}; N.jds = {}; N.doneQ = []; N.next = []; N.capped = []; return 'cleared'; };
N.frame = url => new Promise(res => { const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;left:-6000px;top:0;width:1200px;height:800px;border:0';
  f.onload = () => res(f); f.src = url; document.body.appendChild(f); setTimeout(() => res(f), 15000); });
// Naukri's own jobAge filter lets old reposts through, so every card's "N days ago" is re-checked against the checkpoint window
N.fresh = p => { p = (p || '').toLowerCase(); if (/hour|minute|just now|today|few hours/.test(p)) return true; const m = p.match(/(\d+)\+?\s*day/); return !!m && !/\+/.test(p) && +m[1] <= (CFG.freshDays || CFG.jobAge); };
N.readCards = async url => { const f = await N.frame(url); let d; try { d = f.contentDocument; d.body; } catch (e) { f.remove(); return { err: 'blocked' }; }
  for (let i = 0; i < 24; i++) { if (d.querySelector('.srp-jobtuple-wrapper') || /no result/i.test(d.body.innerText)) break; await sleep(500); }
  const out = [...d.querySelectorAll('.srp-jobtuple-wrapper')].map(c => { const t = c.querySelector('a.title'); const href = t?.href || '';
    return { id: (href.match(/-(\d{12})(?:\?|$)/) || [])[1] || href, title: t?.innerText.trim(), co: c.querySelector('a.comp-name')?.innerText.trim(), exp: c.querySelector('.expwdth')?.innerText.trim(),
      sal: c.querySelector('.sal-wrap')?.innerText.trim() || '', posted: c.querySelector('.job-post-day')?.innerText.trim() || '', loc: c.querySelector('.locWdth')?.innerText.trim() || '',
      tags: [...c.querySelectorAll('.tags-gt li')].map(x => x.innerText.trim()), href }; });
  f.remove(); return out; };
// optional CFG.nkLocs = [[url slug, l param], ...] for other cities; optional CFG.wfh = Naukri wfhType (0 = work from office)
const LOCS = CFG.nkLocs || [['hyderabad-secunderabad', 'hyderabad%2F%20secunderabad']];
N.queries = () => LOCS.flatMap(([city, l]) => [...CFG.cos.map(k => ({ k, type: 'co', city, l })), ...CFG.kws.map(k => ({ k, type: 'kw', city, l }))]);
const qkey = j => j.type + ':' + j.k + (j.city === LOCS[0][0] ? '' : '/' + j.city) + '@' + j.page;
N.pending = () => [...N.next, ...N.queries().filter(q => !N.doneQ.includes(qkey({ ...q, page: 1 }))).map(q => ({ ...q, page: 1 }))];
// batched like LinkedIn: call repeatedly until pending is 0 (a call that runs past ~30 s times out in the browser tool)
N.collect = async (max = 24) => { N.status = 'collecting'; let ran = 0; const queue = N.pending();
  const worker = async () => { while (queue.length && ran < max) { const job = queue.shift(); ran++;
    const slug = job.k.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    const url = '/' + slug + '-jobs-in-' + job.city + (job.page > 1 ? '-' + job.page : '') + '?k=' + encodeURIComponent(job.k) + '&l=' + job.l + '&jobAge=' + CFG.jobAge + (CFG.wfh != null ? '&wfhType=' + CFG.wfh : '');
    let r; try { r = await N.readCards(url); } catch (e) { r = { err: String(e) }; }
    if (!Array.isArray(r)) { N.errs.push(qkey(job)); continue; }
    let fresh = 0; for (const c of r) { const ok = N.fresh(c.posted); if (ok) fresh++;
      if (!N.cards[c.id]) N.cards[c.id] = { ...c, fresh: ok, tier: tier(c.co), kws: [job.type + ':' + job.k] }; else N.cards[c.id].kws.push(job.type + ':' + job.k); }
    N.doneQ.push(qkey(job)); N.next = N.next.filter(n => qkey(n) !== qkey(job));
    const more = r.length >= 18 && fresh >= 3;
    if (more && job.page < (job.type === 'co' ? 3 : 6)) { const nx = { ...job, page: job.page + 1 }; N.next.push(nx); queue.push(nx); }
    else if (more) N.capped.push(job.type + ':' + job.k);
    save(); await sleep(500); } };
  await Promise.all([worker(), worker()]); N.status = N.pending().length ? 'batchDone' : 'collected'; save();
  const all = Object.values(N.cards); return { cards: all.length, fresh: all.filter(c => c.fresh).length, pending: N.pending().length, capped: N.capped.length, errs: N.errs.slice(-5) }; };
N.toRead = () => Object.values(N.cards).filter(c => c.fresh && c.title && !SKIP.test(c.title) && (!N.jds[c.id] || (!N.jds[c.id].jd && (N.jds[c.id].fail || 0) < 2))).sort((a, b) => (a.tier - b.tier) || (LOW.test(a.title) - LOW.test(b.title)));
N.readJD = async c => { const f = await N.frame(c.href); let d; try { d = f.contentDocument; d.body; } catch (e) { f.remove(); return null; }
  for (let i = 0; i < 20; i++) { if (/Key Skills/i.test(d.body.innerText) && d.body.innerText.length > 1500) break; await sleep(500); }
  const t = d.body.innerText; const a = t.search(/Job description/i); let b = t.search(/Key Skills/i); if (b < 0) b = t.search(/Report this job|About company/i);
  let keys = []; const kn = [...d.querySelectorAll('*')].find(e => e.children.length === 0 && /^Key Skills$/i.test(e.textContent.trim()));
  if (kn) { const cont = kn.parentElement.parentElement || kn.parentElement; keys = [...cont.querySelectorAll('a,span,div')].filter(e => e.children.length === 0).map(e => e.textContent.trim()).filter(x => x && !/^Key Skills$/i.test(x) && x.length < 40); }
  f.remove(); return { jd: t.slice(a >= 0 ? a : 0, b > a ? b : undefined).slice(0, 5000), keys: [...new Set(keys)].slice(0, 30) }; };
N.empty = () => Object.values(N.jds).filter(j => !j.jd && (j.fail || 0) >= 2).length;
N.runJDs = async (max = 25) => { const q = N.toRead().slice(0, max);
  const w = async () => { while (q.length) { const c = q.shift(); let r = null; try { r = await N.readJD(c); } catch (e) {}
    N.jds[c.id] = r && r.jd ? r : { jd: '', keys: (r || {}).keys || [], fail: ((N.jds[c.id] || {}).fail || 0) + 1 }; save(); await sleep(400); } };
  await Promise.all([w(), w()]); return { left: N.toRead().length, read: Object.values(N.jds).filter(j => j.jd).length, empty: N.empty(), errs: N.errs.slice(-3) }; };
N.send = part => { const ids = Object.keys(N.jds).filter(k => N.jds[k] && N.jds[k].jd), per = 60, chunk = ids.slice(Math.max(0, part - 1) * per, part * per);
  if (part > 0 && !chunk.length) return { done: true };
  const all = Object.values(N.cards), fresh = all.filter(c => c.fresh);
  const payload = part === 0
    ? { name: 'naukri', counts: { seen: all.length, fresh: fresh.length, keywordQueries: CFG.kws.length, companyQueries: CFG.cos.length, jdsRead: ids.length, emptyJDs: N.empty() }, companyQueries: CFG.cos, notRun: N.pending().map(qkey), capped: N.capped, errs: N.errs,
        cards: fresh.map(c => ({ id: c.id, title: c.title, co: c.co, exp: c.exp, sal: c.sal, posted: c.posted, loc: c.loc, tags: c.tags, href: c.href, tier: c.tier, kws: c.kws.slice(0, 4) })), jds: {} }
    : { name: 'naukri_' + part, cards: [], jds: Object.fromEntries(chunk.map(k => [k, { jd: N.jds[k].jd.slice(0, 5000), keys: N.jds[k].keys.filter(x => x.length < 30).slice(0, 14) }])) };
  const url = 'http://127.0.0.1:8767/ingest?name=' + payload.name + '&d=' + encodeURIComponent(JSON.stringify(payload));
  setTimeout(() => { location.href = url; }, 300); return { part, chars: url.length }; };
}
try { localStorage.setItem('__jh_lib_nk', '(' + lib.toString() + ')()'); } catch (e) {}
lib(); ({ cards: Object.keys(__N.cards).length, toRead: __N.toRead().length });
