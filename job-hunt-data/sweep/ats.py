"""ATS estimate for one tailored resume against one job description (target: 90+).

    python ats.py tmp/<cv.filename_prefix>_<slug>.md tmp/<slug>_jd.txt

Same 100-point scheme as the dashboard's resume score: format 30 + structure 20 + content 20 + keywords 30.
Keywords = share of the JD's known skills (lexicon.py) written on the resume. It is a heuristic, not any
employer's real ATS. Never raise it by adding skills the user doesn't have: report what is missing instead."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lexicon import skills

VERB = re.compile(r'^(built|delivered|shipped|implemented|integrated|validated|containeri[sz]ed|secured|led|executed|reduced|designed|fixed|gave|tuned|mentored|'
                  r'automated|developed|created|deployed|engineered|optimi[sz]ed|migrated|launched|owned|improved|wrote|presented|trained|evaluated|scaled|'
                  r'converted|generated|orchestrated|architected|refactored|monitored|managed|coordinated|analy[sz]ed|researched|published|tested)\b', re.I)


def score(md, jd):
    body = re.sub(r'[*_`#>]', '', md)
    bullets = [b.strip() for b in re.findall(r'^\s*-\s+(.+)$', md, re.M)]
    exp = md.split('## Experience', 1)[-1].split('## Projects', 1)[0]
    exp_bullets = [re.sub(r'[*_`]', '', b).strip() for b in re.findall(r'^\s*-\s+(.+)$', exp, re.M)]
    heads = {h.strip().lower() for h in re.findall(r'^##\s+(.+)$', md, re.M)}
    words = len(body.split())
    parts = {
        # render_cv.py output: single column, no tables, images, text boxes or header/footer, standard font
        'format': 30,
        'structure': sum([
            8 * len(heads & {'professional summary', 'skills', 'experience', 'education'}) // 4,
            4 if re.search(r'@\S+\.\w+', md) and re.search(r'\+?\d[\d ]{9,}', md) else 0,
            4 if all(re.search(r'[A-Z][a-z]{2} \d{4} – (?:Present|[A-Z][a-z]{2} \d{4})', h) for h in re.findall(r'^###\s+(.+\|.+\|.+)$', exp, re.M)) else 2,
            2,   # experience is written newest first by the template
            2]), # markdown headings render as real headings
        'content': sum([
            4 if 400 <= words <= 1000 else 2,
            round(6 * min(1, sum(bool(re.search(r'\d', b)) for b in exp_bullets) / max(1, len(exp_bullets)) / 0.6)),
            round(5 * min(1, sum(bool(VERB.match(b)) for b in exp_bullets) / max(1, len(exp_bullets)) / 0.8)),
            0 if re.search(r'\b(I|my|me)\b', body) else 3,
            2 if sum(len(b.split()) for b in exp_bullets) / max(1, len(exp_bullets)) <= 28 else 1])}
    want = {c for c, _ in skills(jd)}
    have = {c for c, _ in skills(md)}
    hit = want & have
    parts['keywords'] = round(30 * len(hit) / max(1, len(want)))
    total = sum(parts.values())
    return {'total': total, 'parts': parts, 'jd_skills': len(want), 'on_resume': sorted(hit), 'missing': sorted(want - have),
            'note': None if want else 'JD names no known skills: keyword points are not meaningful'}


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    r = score(open(sys.argv[1], encoding='utf-8').read(), open(sys.argv[2], encoding='utf-8').read())
    print(json.dumps(r, indent=1))
    print(('PASS' if r['total'] >= 90 else 'BELOW 90') + f": ATS {r['total']}/100")
