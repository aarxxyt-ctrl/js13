import json, os, re, sys
from datetime import date, timedelta
d = json.load(open('news.json')); e = json.load(open('editions.json')); bad = []
def ok(c, m):
    if not c: bad.append(m)
S = d['sources']; names = {s['n'] for s in S}
ok(len(S) == 12 and all(sum(s['s'] == k for s in S) == 4 for k in ('left', 'center', 'right')), 'need 12 sources, 4 per side')
ok({'alert', 'war', 'updated', 'photos', 'spots', 'watch'} <= d.keys(), 'missing top-level key')
A = d.get('alert')
ok(A is None or (A.get('level') in ('red', 'black') and all(A.get(k) for k in ('h', 'es', 'u', 'since'))), 'bad alert')
for s in S:
    for x in s['i']: ok(x['d'][:10] <= (date.today() + timedelta(days=1)).isoformat(), 'future date: ' + x['t'])
for b in d['blend']:
    ok(all(b.get(k) for k in ('id', 'h', 'p', 'agree', 'at', 'place', 'cov', 'es')), 'missing field: ' + b.get('id', '?'))
    ok(set(b['cov']) <= names, 'unknown outlet in cov: ' + b['id'])
    ok(b.get('photo') is None or b['photo'] in d['photos'], 'unknown photo: ' + b['id'])
    for k in ('left', 'center', 'right'):
        ok(k in b and (b[k] is None or (len(b[k]) == 2 and b['es'].get(k))), f'bad {k}: ' + b['id'])
def urls(x):
    if isinstance(x, dict):
        for v in x.values(): yield from urls(v)
    elif isinstance(x, list):
        for v in x: yield from urls(v)
    elif isinstance(x, str) and re.match(r'\w+://', x): yield x
ok(all(u.startswith('https://') for u in urls(d)), 'a link is not https')
ok(len(e) <= 20 and all(os.path.exists(f"ed/{x['id']}.json") for x in e), 'editions do not match ed/')
print('\n'.join(bad) or 'OK'); sys.exit(bool(bad))
