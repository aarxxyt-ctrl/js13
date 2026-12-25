"""Builds the globe's map pictures (NASA GIBS, public domain) and country facts (World Bank, CC BY 4.0)."""
import io, json, sys, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageStat
UA = {'User-Agent': 'JS13 news map (+https://github.com/aarxxyt-ctrl/js13)'}
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception as e: err = e
    raise err
def world(layer, w, day=None, n=4):
    out = Image.new('RGB', (w, w // 2)); s = w // n; d = 360 / n
    for x in range(n):
        for y in range(n // 2):
            q = dict(SERVICE='WMS', REQUEST='GetMap', VERSION='1.1.1', LAYERS=layer, STYLES='', FORMAT='image/jpeg', SRS='EPSG:4326', WIDTH=s, HEIGHT=s,
                     BBOX=f'{-180+x*d},{90-(y+1)*d},{-180+(x+1)*d},{90-y*d}')
            if day: q['TIME'] = day
            out.paste(Image.open(io.BytesIO(get('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?' + urllib.parse.urlencode(q)))).convert('RGB'), (x*s, y*s))
    print(layer, day, out.size, [round(v) for v in ImageStat.Stat(out).mean]); return out
def facts():
    out = {}
    for k, code in dict(pop='SP.POP.TOTL', gdp='NY.GDP.MKTP.CD', mil='MS.MIL.XPND.CD', troops='MS.MIL.TOTL.P1').items():
        d = json.loads(get(f'https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&mrnev=1&per_page=400'))[1]
        for r in d:
            if r['value'] and r['countryiso3code']: out.setdefault(r['countryiso3code'], {})[k] = [round(r['value']), int(r['date'])]
        print(code, len(d))
    return out
if __name__ == '__main__':
    dst = sys.argv[1]
    if sys.argv[2] == 'all':
        world('BlueMarble_ShadedRelief_Bathymetry', 8192).save(dst + '/day.jpg', quality=84, progressive=True)
        for l in ('VIIRS_CityLights_2012', 'VIIRS_Black_Marble'):
            try: world(l, 4096, None if '2012' in l else '2016-01-01').save(dst + '/night.jpg', quality=82, progressive=True); break
            except Exception as e: print(l, e)
        json.dump(facts(), open(dst + '/facts.json', 'w'), separators=(',', ':'))
    day = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
    world('VIIRS_NOAA20_CorrectedReflectance_TrueColor', 4096, day).save(dst + '/sat.jpg', quality=80, progressive=True)
    json.dump(dict(day=day), open(dst + '/sat.json', 'w'))
