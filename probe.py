"""Finds each local outlet's public news feed. Writes feeds.json. Honest user agent, no workarounds: a site that refuses is skipped."""
import json, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from check import parse, UA
ST = 'AL Alabama,AK Alaska,AZ Arizona,AR Arkansas,CA California,CO Colorado,CT Connecticut,DE Delaware,FL Florida,GA Georgia,HI Hawaii,ID Idaho,IL Illinois,IN Indiana,IA Iowa,KS Kansas,KY Kentucky,LA Louisiana,ME Maine,MD Maryland,MA Massachusetts,MI Michigan,MN Minnesota,MS Mississippi,MO Missouri,MT Montana,NE Nebraska,NV Nevada,NH New_Hampshire,NJ New_Jersey,NM New_Mexico,NY New_York,NC North_Carolina,ND North_Dakota,OH Ohio,OK Oklahoma,OR Oregon,PA Pennsylvania,RI Rhode_Island,SC South_Carolina,SD South_Dakota,TN Tennessee,TX Texas,UT Utah,VT Vermont,VA Virginia,WA Washington,WV West_Virginia,WI Wisconsin,WY Wyoming'
def get(u, n=3_000_000):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=12); return r.geturl(), r.read(n)
def good(u, dom):
    try:
        base = '.'.join(dom.split('.')[-3:] if len(dom.split('.')[-2]) <= 3 and len(dom.split('.')) > 2 else dom.split('.')[-2:])
        x = parse(get(u)[1], base, datetime.now(timezone.utc), 10); return len(x) if len(x) >= 3 else 0
    except Exception: return 0
def find(job):
    cc, dom, tag, fixed = job
    if fixed: return cc, dom, tag, fixed, good(fixed, dom)
    c, home = [], None
    for h in (f'https://www.{dom}/', f'https://{dom}/'):
        try:
            home, b = get(h, 600_000); s = b.decode('utf8', 'ignore')
            for l in re.findall(r'<link[^>]+>', s, re.I):
                if re.search(r'application/(rss|atom)\+xml', l, re.I):
                    m = re.search(r'href=["\']?([^"\'\s>]+)', l)
                    if m and 'comment' not in l.lower(): c.append(urllib.parse.urljoin(home, m[1].replace('&amp;', '&')))
            break
        except Exception as e: err = e
    root = (home or f'https://www.{dom}/').split('/')[0] + '//' + (home or f'https://www.{dom}/').split('/')[2]
    c = c[:4] + [root + p for p in ('/feed/', '/rss.xml', '/rss', '/index.rss', '/feed', '/rss/', '/arc/outboundfeeds/rss/?outputType=xml', '/feeds/rss.xml')]
    for u in dict.fromkeys(c):
        n = good(u, dom)
        if n: return cc, dom, tag, u, n
    return cc, dom, tag, None, 0
FIX = {'rfi.fr': 'https://www.rfi.fr/cn/rss', 'dw.com': 'https://rss.dw.com/rdf/rss-chi-all', 'ecns.cn': 'https://www.ecns.cn/rss/rss.xml', 'people.com.cn': 'http://www.people.com.cn/rss/politics.xml', 'folha.uol.com.br': 'https://feeds.folha.uol.com.br/emcimadahora/rss091.xml', 'g1.globo.com': 'https://g1.globo.com/rss/g1/', 'nhk.or.jp': 'https://www3.nhk.or.jp/rss/news/cat0.xml', 'asahi.com': 'https://www.asahi.com/rss/asahi/newsheadlines.rdf',
 'mainichi.jp': 'https://mainichi.jp/rss/etc/mainichi-flash.rss', 'lemonde.fr': 'https://www.lemonde.fr/rss/une.xml', 'lefigaro.fr': 'https://www.lefigaro.fr/rss/figaro_actualites.xml', 'france24.com': 'https://www.france24.com/fr/rss', 'spiegel.de': 'https://www.spiegel.de/schlagzeilen/index.rss',
 'tagesschau.de': 'https://www.tagesschau.de/index~rss2.xml', 'welt.de': 'https://www.welt.de/feeds/latest.rss', 'elpais.com': 'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada', 'elmundo.es': 'https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml', 'ansa.it': 'https://www.ansa.it/sito/ansait_rss.xml',
 'repubblica.it': 'https://www.repubblica.it/rss/homepage/rss2.0.xml', 'nos.nl': 'https://feeds.nos.nl/nosnieuwsalgemeen', 'theguardian.com': 'https://www.theguardian.com/uk/rss', 'news.sky.com': 'https://feeds.skynews.com/feeds/rss/uk.xml', 'telegraph.co.uk': 'https://www.telegraph.co.uk/rss.xml', 'independent.co.uk': 'https://www.independent.co.uk/news/uk/rss',
 'cbc.ca': 'https://www.cbc.ca/webfeed/rss/rss-topstories', 'globalnews.ca': 'https://globalnews.ca/feed/', 'pravda.com.ua': 'https://www.pravda.com.ua/rss/view_news/', 'tass.ru': 'https://tass.ru/rss/v2.xml', 'ria.ru': 'https://ria.ru/export/rss2/archive/index.xml', 'meduza.io': 'https://meduza.io/rss/all', 'themoscowtimes.com': 'https://www.themoscowtimes.com/rss/news',
 'aa.com.tr': 'https://www.aa.com.tr/tr/rss/default?cat=guncel', 'hurriyet.com.tr': 'https://www.hurriyet.com.tr/rss/anasayfa', 'ynet.co.il': 'https://www.ynet.co.il/Integration/StoryRss2.xml', 'jpost.com': 'https://www.jpost.com/rss/rssfeedsfrontpage.aspx', 'irna.ir': 'https://www.irna.ir/rss', 'tasnimnews.com': 'https://www.tasnimnews.com/fa/rss/feed/0/8/0/',
 'iranintl.com': 'https://www.iranintl.com/feed', 'radiofarda.com': 'https://www.radiofarda.com/api/', 'aljazeera.com': 'https://www.aljazeera.com/xml/rss/all.xml', 'thehindu.com': 'https://www.thehindu.com/news/national/feeder/default.rss', 'indianexpress.com': 'https://indianexpress.com/section/india/feed/', 'ndtv.com': 'https://feeds.feedburner.com/ndtvnews-top-stories',
 'timesofindia.indiatimes.com': 'https://timesofindia.indiatimes.com/rssfeedstopstories.cms', 'news.cn': 'http://www.xinhuanet.com/english/rss/worldrss.xml', 'chinadaily.com.cn': 'https://www.chinadaily.com.cn/rss/china_rss.xml', 'globaltimes.cn': 'https://www.globaltimes.cn/rss/outbrain.xml', 'scmp.com': 'https://www.scmp.com/rss/2/feed', 'rthk.hk': 'https://rthk9.rthk.hk/rthk/news/rss/c_expressnews_clocal.xml',
 'ltn.com.tw': 'https://news.ltn.com.tw/rss/all.xml', 'taipeitimes.com': 'https://www.taipeitimes.com/xml/index.rss', 'yna.co.kr': 'https://www.yna.co.kr/rss/news.xml', 'hani.co.kr': 'https://www.hani.co.kr/rss/', 'chosun.com': 'https://www.chosun.com/arc/outboundfeeds/rss/?outputType=xml', 'vnexpress.net': 'https://vnexpress.net/rss/tin-moi-nhat.rss', 'tuoitre.vn': 'https://tuoitre.vn/rss/tin-moi-nhat.rss',
 'inquirer.net': 'https://newsinfo.inquirer.net/feed', 'philstar.com': 'https://www.philstar.com/rss/headlines', 'channelnewsasia.com': 'https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml', 'straitstimes.com': 'https://www.straitstimes.com/news/singapore/rss.xml', 'cnnindonesia.com': 'https://www.cnnindonesia.com/nasional/rss', 'abc.net.au': 'https://www.abc.net.au/news/feed/51120/rss.xml',
 'smh.com.au': 'https://www.smh.com.au/rss/feed.xml', 'news.com.au': 'https://www.news.com.au/content-feeds/latest-news-national/', 'rnz.co.nz': 'https://www.rnz.co.nz/rss/national.xml', 'rte.ie': 'https://www.rte.ie/feeds/rss/?index=/news/', 'svt.se': 'https://www.svt.se/rss.xml', 'nrk.no': 'https://www.nrk.no/toppsaker.rss', 'dr.dk': 'https://www.dr.dk/nyheder/service/feeds/allenyheder', 'yle.fi': 'https://feeds.yle.fi/uutiset/v1/majorHeadlines/YLE_UUTISET.rss',
 'orf.at': 'https://rss.orf.at/news.xml', 'kathimerini.gr': 'https://www.kathimerini.gr/rss', 'infobae.com': 'https://www.infobae.com/arc/outboundfeeds/rss/?outputType=xml', 'clarin.com': 'https://www.clarin.com/rss/lo-ultimo/', 'lanacion.com.ar': 'https://www.lanacion.com.ar/arc/outboundfeeds/rss/?outputType=xml'}
if __name__ == '__main__':
    J = []
    for l in open('places.txt'):
        cc, ds = l.strip().split('|')
        for d in ds.split():
            d, _, t = d.partition(':'); J.append((cc, d, t, FIX.get(d)))
    for s in ST.split(','):
        a, n = s.split(' '); J.append(('US-' + a, 'thecentersquare.com', '', f'https://www.thecentersquare.com/search/?f=rss&t=article&c={n.lower()}&l=25&s=start_time&sd=desc'))
    for a2, slug in json.load(open('slugs.json')).items(): J.append((a2, 'theguardian.com', 'o', f'https://www.theguardian.com/world/{slug}/rss'))
    for a3, d, u in json.load(open('regional.json')): J.append((a3, d, 'o', u))
    with ThreadPoolExecutor(24) as p: R = list(p.map(find, J))
    # a fixed address that failed gets one try the normal way
    again = [i for i, r in enumerate(R) if not r[4] and J[i][3] and J[i][2] != 'o' and r[1] not in ('thecentersquare.com', 'theguardian.com', 'allafrica.com', 'caribbeannationalweekly.com')]
    with ThreadPoolExecutor(24) as p:
        for i, r in zip(again, p.map(find, [J[i][:3] + (None,) for i in again])): R[i] = r
    out = {}
    for cc, d, t, u, n in R:
        if n: out.setdefault(cc, []).append([d, t, u])
        else: print('no', cc, d)
    print(len(out), 'places;', {k: len(v) for k, v in out.items()})
    json.dump(out, open(sys.argv[1], 'w'), indent=0)
