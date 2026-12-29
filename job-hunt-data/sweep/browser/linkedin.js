// LinkedIn sweep library. Run on https://www.linkedin.com/jobs/ (signed in as the user), in a FOREGROUND tab.
// 1. paste the `window.__JH_CFG = ...` line that `python sweep/plan.py` prints, then this whole file.
// 2. await __L.runBatch()  until __L.pending().length === 0   (24 search pages per call; reload + re-paste if the tab slows)
// 3. await __L.runJDs()    until __L.toRead().length === 0     (22 descriptions per call)
// 4. __L.send(0), __L.send(1), ... until it returns done: true  (each call navigates to the local receiver, which goes back)
// State lives in localStorage['__jh_li'], so a reload loses nothing. Clear it at the start of a new run: __L.reset().
function lib() {
// after a reload: new Function(localStorage.getItem('__jh_lib_li'))()  restores the library and its config
const CFG = window.__JH_CFG || JSON.parse(localStorage.getItem('__jh_cfg') || 'null');
if (!CFG) throw new Error('paste the __JH_CFG line from plan.py first');
localStorage.setItem('__jh_cfg', JSON.stringify(CFG));
const T1 = new RegExp(CFG.tier1, 'i'), T2 = new RegExp(CFG.tier2, 'i'), SVC = new RegExp(CFG.services, 'i');
const SKIP = new RegExp(CFG.skipTitle, 'i'), LOW = new RegExp(CFG.lowTitle, 'i');
const tier = co => (T1.test(co || '') && !SVC.test(co || '')) ? 1 : (T2.test(co || '') && !SVC.test(co || '')) ? 2 : 3;
let ls = {}; try { ls = JSON.parse(localStorage.getItem('__jh_li') || '{}'); } catch (e) {}
// next = continuation pages still to read (persisted, so a batch boundary or reload never drops page 2+); capped = queries that hit the page limit
const L = window.__L = { CFG, tier, cards: ls.cards || {}, jds: ls.jds || {}, doneQ: ls.doneQ || [], next: ls.next || [], capped: ls.capped || [], errs: [], status: 'idle', ran: 0 };
const sleep = ms => new Promise(r => setTimeout(r, ms)); L.sleep = sleep;
const save = () => { try { localStorage.setItem('__jh_li', JSON.stringify({ cards: L.cards, jds: L.jds, doneQ: L.doneQ, next: L.next, capped: L.capped })); } catch (e) { L.errs.push('localStorage full: send() what you have, then continue'); } }; L.save = save;
L.reset = () => { localStorage.removeItem('__jh_li'); L.cards = {}; L.jds = {}; L.doneQ = []; L.next = []; L.capped = []; return 'cleared'; };
// search pages render off-screen; job pages render their description only when the frame is on-screen (opacity 0 is fine)
L.frame = (url, onscreen) => new Promise(res => { const f = document.createElement('iframe');
  f.style.cssText = onscreen ? 'position:fixed;left:0;top:0;width:1300px;height:900px;border:0;opacity:0;pointer-events:none;z-index:-1' : 'position:fixed;left:-6000px;top:0;width:1300px;height:900px;border:0';
  f.onload = () => res(f); f.src = url; document.body.appendChild(f); setTimeout(() => res(f), 15000); });
L.readCards = async url => { const f = await L.frame(url); let d; try { d = f.contentDocument; d.body; } catch (e) { f.remove(); return { err: 'blocked' }; }
  for (let i = 0; i < 24; i++) { if (d.querySelector('div[role=button][componentkey^="job-card-component-ref-"]')) break; await sleep(500); }
  const first = d.querySelector('div[componentkey^="job-card-component-ref-"]'); let sc = first; while (sc && sc.scrollHeight <= sc.clientHeight + 5) sc = sc.parentElement;
  for (let i = 0; i < 10; i++) { if (sc) sc.scrollTop += 700; await sleep(300); }
  const out = []; d.querySelectorAll('div[role=button][componentkey^="job-card-component-ref-"]').forEach(c => {
    const id = c.getAttribute('componentkey').replace('job-card-component-ref-', '');
    const lines = c.innerText.split('\n').map(s => s.trim()).filter((s, i, a) => s && s !== a[i - 1] && !/Verified job|school alumni|connections?\b|^Viewed$|^Saved$|^·$|^Easy Apply$|early applicant|Actively reviewing|^Promoted$/.test(s));
    out.push({ id, title: lines[0], co: lines[1], loc: lines[2], applied: lines.includes('Applied') }); });
  f.src = 'about:blank'; f.remove(); return out; };
// priority 1 companies by name first, then every skill / designation keyword (which returns all employers)
L.queries = () => [...CFG.cos.map(k => ({ k, type: 'co' })), ...CFG.kws.map(k => ({ k, type: 'kw' }))];
const qkey = j => j.type + ':' + j.k + '@' + j.start;
L.pending = () => [...L.next, ...L.queries().filter(q => !L.doneQ.includes(q.type + ':' + q.k + '@0')).map(q => ({ ...q, start: 0 }))];
L.runBatch = async (max = 24) => { L.status = 'collecting'; L.ran = 0; const queue = L.pending();
  const worker = async () => { while (queue.length && L.ran < max) { const job = queue.shift(); L.ran++;
    const url = '/jobs/search-results/?keywords=' + encodeURIComponent(job.k) + '&geoId=' + CFG.geoId + '&f_TPR=' + CFG.tpr + '&sortBy=DD&start=' + job.start;
    let r; try { r = await L.readCards(url); } catch (e) { r = { err: String(e) }; }
    if (!Array.isArray(r)) { L.errs.push(qkey(job)); continue; }   // stays pending (start 0) or in next (later pages): retried next batch
    let own = 0; for (const c of r) { if (job.type === 'co' && (c.co || '').toLowerCase().includes(job.k.toLowerCase().split(' ')[0])) own++;
      if (!L.cards[c.id]) L.cards[c.id] = { ...c, tier: tier(c.co), kws: [job.type + ':' + job.k] }; else L.cards[c.id].kws.push(job.type + ':' + job.k); }
    L.doneQ.push(qkey(job)); L.next = L.next.filter(n => qkey(n) !== qkey(job));
    // keep paging while the page is full: company queries while they still return that company, keyword queries up to 8 pages
    const more = r.length >= 20 && (job.type === 'co' ? own >= 10 : true);
    if (more && job.start < (job.type === 'co' ? 100 : 175)) { const nx = { ...job, start: job.start + 25 }; L.next.push(nx); queue.unshift(nx); }
    else if (more) L.capped.push(job.type + ':' + job.k);
    save(); await sleep(400); } };
  await Promise.all([worker(), worker()]); L.status = L.pending().length ? 'batchDone' : 'collected'; save();
  return { cards: Object.keys(L.cards).length, pending: L.pending().length, capped: L.capped.length, errs: L.errs.slice(-5) }; };
// guardrail: read every card except non-engineering functions and lead/principal titles; order by priority tier, senior titles last
L.relevant = c => c.title && !SKIP.test(c.title);
// a failed read is retried once more; after 2 failures it counts as "empty" and must be reported, not hidden
L.toRead = () => Object.values(L.cards).filter(c => L.relevant(c) && (!L.jds[c.id] || (!L.jds[c.id].text && (L.jds[c.id].fail || 0) < 2))).sort((a, b) => (a.tier - b.tier) || (LOW.test(a.title) - LOW.test(b.title))).map(c => c.id);
L.readJD = async id => { const f = await L.frame('/jobs/view/' + id + '/', true); let d; try { d = f.contentDocument; d.body; } catch (e) { f.remove(); return null; }
  let t = ''; for (let i = 0; i < 20; i++) { const m = d.querySelector('main'); t = m ? m.innerText : ''; if (/About the job/.test(t) && t.length > 800) break; await sleep(500); }
  const a = t.indexOf('About the job'); let b = t.indexOf('Set alert for similar jobs', a); if (b < 0) b = t.indexOf('About the company', a);
  const head = t.slice(0, a > 0 ? a : 300).replace(/\s+/g, ' '); const posted = (head.match(/(\d+\s+(?:minute|hour|day|week)s?\s+ago)/) || [])[1] || '';
  f.src = 'about:blank'; f.remove(); return a < 0 ? null : { text: t.slice(a, b > a ? b : a + 8000).slice(0, 5000), posted }; };
// LinkedIn's guest endpoints (plain fetch, no iframes): the full app in iframes froze the tab twice on 2026-11-20.
// shortcut: the 'applied' flag isn't on guest cards; merge.py marks applications from the tracker instead
const strip = s => s.replace(/<br\s*\/?>|<\/(p|li|div|h\d)>/gi, '\n').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/&nbsp;/g, ' ').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
const get = async u => { for (let i = 0; i < 4; i++) { const r = await fetch(u, { credentials: 'omit' }); if (r.ok) return r.text(); if (r.status === 400 || r.status === 404) return ''; await sleep(3000 * (i + 1)); } throw new Error('http'); };
L.readCards = async url => { const q = new URLSearchParams(url.split('?')[1]); const start = +q.get('start') || 0; const out = [], seen = new Set();
  for (const s of [start, start + 10, start + 20]) { q.set('start', s); const h = await get('https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?' + q.toString());
    const lis = h.split(/<li\b/).slice(1); if (!lis.length) break;
    for (const li of lis) { const id = (li.match(/jobPosting:(\d+)/) || [])[1]; if (!id || seen.has(id)) continue; seen.add(id);
      const f = c => strip((li.match(new RegExp('class="[^"]*' + c + '[^"]*"[^>]*>([\\s\\S]*?)</(?:h3|h4|span|a)>')) || [])[1] || '');
      out.push({ id, title: f('base-search-card__title'), co: f('hidden-nested-link') || f('base-search-card__subtitle'), loc: f('job-search-card__location'), applied: false }); }
    if (lis.length < 10) break; await sleep(250); }
  return out; };
L.readJD = async id => { const h = await get('https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/' + id); const m = h.match(/show-more-less-html__markup[^>]*>([\s\S]*?)<\/div>/);
  if (!m) return null; const crit = strip((h.match(/description__job-criteria-list[^>]*>([\s\S]*?)<\/ul>/) || [])[1] || '');
  return { text: ('About the job\n' + strip(m[1]) + '\n' + crit).slice(0, 5000), posted: strip((h.match(/posted-time-ago__text[^>]*>([\s\S]*?)<\//) || [])[1] || '') }; };
L.empty = () => Object.values(L.cards).filter(c => L.relevant(c) && L.jds[c.id] && !L.jds[c.id].text && (L.jds[c.id].fail || 0) >= 2).length;
L.runJDs = async (max = 22) => { L.status = 'jds'; L.ran = 0; const q = L.toRead();
  const w = async () => { while (q.length && L.ran < max) { const id = q.shift(); L.ran++; let r = null; try { r = await L.readJD(id); } catch (e) {}
    L.jds[id] = r || { text: '', posted: '', fail: ((L.jds[id] || {}).fail || 0) + 1 }; save(); await sleep(300); } };
  await Promise.all([w(), w()]); L.status = 'jdBatchDone'; save();
  return { left: L.toRead().length, read: Object.values(L.jds).filter(j => j.text).length, empty: L.empty(), errs: L.errs.slice(-3) }; };
// hand over in parts (the receiver accepts ~4 MB per request); part 0 carries every card, later parts carry descriptions
L.send = part => { const ids = Object.keys(L.jds).filter(k => L.jds[k] && L.jds[k].text.length > 200), per = 60, chunk = ids.slice(Math.max(0, part - 1) * per, part * per);
  if (part > 0 && !chunk.length) return { done: true };
  const all = Object.values(L.cards);
  const payload = part === 0
    ? { name: 'linkedin', cos: CFG.cos, kws: CFG.kws, notRun: L.pending().map(qkey), capped: L.capped, emptyJDs: L.empty(), errs: L.errs,
        counts: { total: all.length, companyCards: all.filter(c => c.kws.some(k => k.startsWith('co:'))).length, keywordCards: all.filter(c => c.kws.some(k => k.startsWith('kw:'))).length, jdsRead: ids.length, skippedTitles: all.filter(c => !L.relevant(c)).length },
        cards: Object.fromEntries(all.map(c => [c.id, { id: c.id, title: c.title, co: c.co, loc: c.loc, applied: c.applied, tier: c.tier, kws: c.kws.slice(0, 3) }])), jds: {} }
    : { name: 'linkedin_' + part, cards: {}, jds: Object.fromEntries(chunk.map(k => [k, { text: L.jds[k].text.slice(0, 5000), posted: L.jds[k].posted }])) };
  const url = 'http://127.0.0.1:8767/ingest?name=' + payload.name + '&d=' + encodeURIComponent(JSON.stringify(payload));
  setTimeout(() => { location.href = url; }, 300); return { part, chars: url.length }; };
}
try { localStorage.setItem('__jh_lib_li', '(' + lib.toString() + ')()'); } catch (e) {}
lib(); ({ cards: Object.keys(__L.cards).length, pending: __L.pending().length, toRead: __L.toRead().length });
