"""Reads each country's and state's local outlets. Writes local/<place>.json."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from check import parse, UA
def one(j):
    cc, d, tag, u = j; now = datetime.now(timezone.utc)
    try:
        base = '.'.join(d.split('.')[-3:] if len(d.split('.')) > 2 and len(d.split('.')[-2]) <= 3 else d.split('.')[-2:])
        x = parse(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=15).read(3_000_000), base, now, 10)
        seen, o = set(), []
        for i in x:
            if i['t'] not in seen: seen.add(i['t']); o.append(dict(t=i['t'], u=i['u'], d=i['at']))
        return cc, dict(d=d, tag=tag, i=o[:8])
    except Exception as e: print(cc, d, type(e).__name__); return cc, None
def pick(v):
    """3 per place. Where the press is censored: at least one state-run and at least two independent, when they can be read."""
    s = [x for x in v if x[1] == 's']; i = [x for x in v if x[1] == 'x']; n = [x for x in v if x[1] == '']; o = [x for x in v if x[1] == 'o']
    if i: return (s[:1] + i[:2] + n[:1] + s[1:2])[:4] if len(i) > 1 else (s[:1] + i + n + o + s[1:])[:4]
    return (n + s + o)[:3] if len(n) >= 2 else (n + o + s)[:3]
if __name__ == '__main__':
    F = json.load(open('feeds.json')); J = [(cc, *x) for cc, v in F.items() for x in pick(v)]; os.makedirs(sys.argv[1] + '/local', exist_ok=True); R = {}
    with ThreadPoolExecutor(20) as p:
        for cc, r in p.map(one, J):
            if r and r['i']: R.setdefault(cc, []).append(r)
    at = datetime.now(timezone.utc).isoformat(timespec='seconds')
    EN = {'GB', 'IE', 'CA', 'AU', 'NZ', 'NG', 'GH', 'KE', 'ZA', 'SG', 'PH', 'IN', 'PK', 'JM', 'TT'}
    for cc, o in R.items(): json.dump(dict(at=at, en=cc.startswith('US') or cc in EN, out=o), open(f'{sys.argv[1]}/local/{cc}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({cc: len(o) for cc, o in R.items()}, open(sys.argv[1] + '/index.json', 'w')); print(len(R), 'places', sum(len(o) for o in R.values()), 'outlets')
