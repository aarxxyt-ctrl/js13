"""Free machine translation on GitHub's computers with MADLAD-400 3B (Apache 2.0). Keeps earlier results, only translates what is new."""
import json, os, re, subprocess, sys, time
LANG = 'es fr de pt it nl pl uk ru tr ar fa he hi ur bn zh ja ko vi id th'.split()
def load(p, d):
    try: return json.load(open(p))
    except Exception: return d
def texts(news, live):
    """(first, later): story text first, then headlines"""
    a, b = [], []
    for s in news.get('blend', []):
        a += [s.get(k) for k in ('h', 'p', 'agree', 'place')] + [s[k][0] for k in ('left', 'center', 'right') if s.get(k)]
    a += [x['t'] for x in news.get('spots', []) + news.get('watch', [])]
    if news.get('alert'): a.insert(0, news['alert']['h'])
    for v in (live.get('sources') or {}).values(): b += [x['t'] for x in v[:3]]
    return [t for t in a if t], b
def sane(s, t, lang):
    if not t or len(t) > 2 * len(s) + 14 or len(t) < len(s) * .12: return False
    if re.search(r'(.{4,}?)\1{3,}', t): return False
    if any(w in s and w not in t for w in ('JS13', 'JSSource', 'GeoJS', 'AllSides')): return False  # names stay as they are
    if re.search(r'(.{8,}?)[，,、\s]*\1', t) and not re.search(r'(.{8,}?)[,\s]*\1', s): return False
    n = lambda x: sorted(re.findall(r'\d+', x.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹०१२३४५६७८९০১২৩৪৫৬৭৮৯', '0123456789' * 4))))
    a, b = n(s), n(t)
    if [x for x in b if x not in a]: return False  # a number the original does not have
    return lang in ('zh', 'ja', 'ko', 'hi', 'bn', 'ur') or a == b
def tidy(s, t):
    t = re.sub(r'^(.{2,}?)(?:\s*\1)+$', r'\1', t.strip())
    # one sentence in, one sentence out: drop anything the model adds
    m = re.match(r'^(.{8,}?(?:[^\W\d_]{3,}|\d|[)"»”])[.!?])\s+\S', t)
    if m and not re.search(r'[.!?]\s+\S', s): t = m[1]
    m = re.match(r'^(.{4,}?[。！？।؟])\s*\S', t)
    if m and not re.search(r'[.!?]\s+\S', s): t = m[1]
    return t.rstrip('.。।?؟ ') if s and s[-1] not in '.?!' else t
def main(old, out, model, budget):
    import ctranslate2, sentencepiece
    T0 = time.time(); tr = ctranslate2.Translator(model, compute_type='int8', intra_threads=4)
    sp = sentencepiece.SentencePieceProcessor(next(os.path.join(model, f) for f in os.listdir(model) if f.endswith('.model')))
    fix = load('ui_fix.json', {}); ui = load('ui.json', []); a, b = texts(load('news.json', {}), load(old + '/live.json', {}))
    st = {l: load(f'{old}/i18n/{l}.json', {}) for l in LANG + ['en']}
    if load(old + '/i18n/v.json', {}).get('v') != 5: st = {l: {k: v for k, v in d.items() if v and sane(k, v, l)} for l, d in st.items()}
    def run(l, src):
        parts = [re.split(r'(?<=[a-z0-9)][.!?]) (?=[A-Z])', s) for s in src]; flat = [x for p in parts for x in p]
        r = tr.translate_batch([sp.encode(f'<2{l}> ' + x, out_type=str) for x in flat], batch_type='tokens', max_batch_size=1600, beam_size=4, num_hypotheses=4, max_decoding_length=220)
        o = iter([next((y for h in x.hypotheses for y in [tidy(z, sp.decode(h))] if sane(z, y, l)), None) for z, x in zip(flat, r)])
        res = []
        for s, p in zip(src, parts):
            t = [next(o) for x in p]; ok = all(t); res.append((' ' if l not in ('zh', 'ja', 'th') else '').join(t) if ok else None)
        return res
    loc = []
    for f in sorted(os.listdir(out + '/local')):
        d = load(f'{out}/local/{f}', {})
        if d.get('en'): continue
        for o in d['out']: loc += [x['t'] for x in o['i'][:4]]
    keep = {l: set(ui) | set(a) | set(b) for l in LANG}; keep['en'] = set(loc)
    done = 0
    last = [time.time()]
    def dump():
        os.makedirs(out + '/i18n', exist_ok=True)
        for l, d in st.items():
            d = {k: v and tidy(k, v) for k, v in d.items() if k in keep[l]}; d.update(fix.get(l, {}))
            json.dump(d, open(f'{out}/i18n/{l}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        json.dump(dict(v=5), open(out + '/i18n/v.json', 'w'))
    def batch(l, src):
        nonlocal done
        src = [s for s in dict.fromkeys(src) if s not in st[l] and s not in fix.get(l, {})]
        for i in range(0, len(src), 48):
            if time.time() - T0 > budget: return
            for s, t in zip(src[i:i+48], run(l, src[i:i+48])): st[l][s] = t; done += 1
        print(l, len(src), round(time.time() - T0), 's', flush=True)
        if time.time() - last[0] > 300: dump(); subprocess.run(['bash', '/tmp/save.sh']); last[0] = time.time()
    for l in LANG:
        batch(l, a if l == 'es' else ui + a)
    batch('en', loc)
    for l in LANG: batch(l, b)
    dump(); print({l: [sum(v is None for v in d.values()), len(d)] for l, d in st.items()})
    print('translated', done, 'in', round(time.time() - T0), 's'); print({l: list(st[l].items())[3] for l in ('fr', 'ar', 'zh', 'uk') if len(st[l]) > 3})
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
