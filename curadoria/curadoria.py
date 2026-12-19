import json,urllib.request,urllib.parse,io,re,time,html
from PIL import Image,ImageDraw,ImageFont
SPEC=json.load(open('curadoria/spec.json',encoding='utf8'))
UA={'User-Agent':'VaiVoandoCuradoria/1.0 (https://www.vaivoandomoradadosol.com.br/)'}
def get(url):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40) as r:return r.read()
        except Exception as e:
            print('retry',str(e)[:60]);time.sleep(5*(t+1))
    raise RuntimeError('falhou '+url)
def jget(url):
    for t in range(6):
        d=json.loads(get(url))
        if 'error' not in d:return d
        print('erro API',str(d['error'])[:80],flush=True);time.sleep(10*(t+1))
    return {}
def ok_lic(m):
    l=(m.get('LicenseShortName',{}).get('value') or '').strip()
    u=(m.get('LicenseUrl',{}).get('value') or '').strip()
    L=l.lower()
    if 'nc' in L.replace('-',' ').split() or ' nd' in L or '-nd' in L:return None
    if L.startswith('cc by') or L.startswith('cc0') or 'public domain' in L or L=='pd':return l,u
    return None
def busca(q,n=4):
    api='https://commons.wikimedia.org/w/api.php?'
    data=jget(api+urllib.parse.urlencode(dict(action='query',format='json',list='search',srsearch=q+' filetype:bitmap',srnamespace=6,srlimit=40)))
    titles=[x['title'] for x in data.get('query',{}).get('search',[])]
    out=[]
    for i in range(0,len(titles),8):
        if len(out)>=n:break
        chunk=titles[i:i+8]
        info=jget(api+urllib.parse.urlencode(dict(action='query',format='json',titles='|'.join(chunk),prop='imageinfo',iiprop='url|size|mime|extmetadata',iiurlwidth=1280)))
        pages={p['title']:p for p in info.get('query',{}).get('pages',{}).values()}
        for t in chunk:
            p=pages.get(t) or {}
            ii=(p.get('imageinfo') or [{}])[0]
            if ii.get('mime')!='image/jpeg' or ii.get('width',0)<1500 or ii.get('height',0)<900:continue
            if ii['height']>ii['width']*1.15:continue
            m=ii.get('extmetadata',{});lic=ok_lic(m)
            if not lic:continue
            a=html.unescape(re.sub('<[^>]+>','',m.get('Artist',{}).get('value','') or '')).strip() or 'Autor desconhecido'
            out.append(dict(title=t,author=a[:80],license=lic[0],licenseUrl=lic[1],url=ii['url'],thumb=ii.get('thumburl',ii['url']),page=ii.get('descriptionurl'),w=ii['width'],h=ii['height']))
            if len(out)>=n:break
        time.sleep(1.5)
    return out
import os
prev=json.load(open('curadoria/prev.json',encoding='utf8')) if os.path.exists('curadoria/prev.json') else {}
res={}
font=ImageFont.truetype('social/fonts/Montserrat-Bold.ttf',22)
for dest in SPEC:
    city=dest['city'];res[city]=[]
    sheet=Image.new('RGB',(4*330+20,len(dest['slots'])*260+20),'white');d=ImageDraw.Draw(sheet)
    for si,q in enumerate(dest['slots']):
        old=(prev.get(city) or [[]]*9)[si] if si<len(prev.get(city) or []) else []
        cands=old or busca(q);res[city].append(cands);print(city,si,q,len(cands),flush=True)
        for ci,c in enumerate(cands):
            try:
                im=Image.open(io.BytesIO(get(c['thumb'].replace('/1280px-','/330px-')))).convert('RGB')
                im.thumbnail((320,210));sheet.paste(im,(10+ci*330,10+si*260))
            except Exception as e:print('thumb',e)
            d.text((12+ci*330,222+si*260),f'{si}.{ci} {c["license"][:14]}',font=font,fill='black')
        if not cands:d.text((12,100+si*260),f'{si}: NADA para "{q}"',font=font,fill='red')
        time.sleep(0 if old else 2)
    sheet.save(f'curadoria/out/{city}.jpg',quality=82)
json.dump(res,open('curadoria/out/candidatos.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
