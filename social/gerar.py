import urllib.parse,json,io,os,sys,time,urllib.request,datetime as dt,unicodedata,hashlib
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
base=Path(__file__).resolve().parent
out=Path('instagram')
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
date=now.date().isoformat()
host='https://www.vaivoandomoradadosol.com.br/'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'MoradaDoSolTravel/1.0 ('+host+')'})
    with urllib.request.urlopen(req,timeout=28) as res:
        return res.read(45000000)
def key(t):
    return ''.join(c for c in unicodedata.normalize('NFD',t.lower().strip()) if not unicodedata.combining(c))
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def select():
    catalog=json.loads(get(host+'ofertas.json'))
    age=(now-dt.datetime.fromisoformat(catalog['geradoEm'].replace('Z','+00:00'))).total_seconds()
    if not -900<age<129600: raise ValueError('Catálogo desatualizado')
    offers={}
    for p in catalog['pacotes']:
        if not p.get('evento') and p.get('slug') and any((o.get('iata') in ['GRU','CGH'] or o.get('cidade')=='São Paulo') and any(s[0]>date for s in o['saidas']) for o in p['origens']):
            offers[key(p['destino'])]=p['slug']
    history=[read(p) for p in sorted(out.glob('*/post.json'),reverse=True)]
    used={h['destino'] for h in history if (now.date()-dt.date.fromisoformat(h['date'])).days<=30}
    places=read(base/'destinos.json')
    last=history[0]['country']=='Brasil' if history else False
    places.sort(key=lambda p:((p['country']=='Brasil')==last, sum(h['destino']==p['city'] for h in history),hashlib.sha256((date+p['city']).encode()).hexdigest()))
    return [(p,offers[key(p['city'])]) for p in places if p['city'] not in used and key(p['city']) in offers]
def font(n,italic=False):
    path='C:/Windows/Fonts/' if os.name=='nt' else '/usr/share/fonts/truetype/liberation2/'
    return ImageFont.truetype(path+((('georgiai' if italic else 'arialbd') if os.name=='nt' else ('LiberationSerif-Italic' if italic else 'LiberationSans-Bold'))+'.ttf'),n)
def render(p,i,img,logo):
    city=p['city']
    im=ImageOps.fit(ImageOps.exif_transpose(img).convert('RGB'),(1080,1350),centering=(.5,.38))
    navy=(0,13,45)
    mask=Image.new('L',(1,1350))
    mask.putdata([int(249*min(1,max(0,(y-475)/680))**1.35) for y in range(1350)])
    im.paste(navy,(0,0,1080,1350),mask.resize(im.size))
    im.paste(logo,(860,54),logo)
    d=ImageDraw.Draw(im)
    def label(txt,y,n,color='white',x=65,width=950,italic=False):
        while n>22 and d.textlength(txt,font=font(n,italic))>width:n-=1
        if d.textlength(txt,font=font(n,italic))>width: raise ValueError('Texto longo')
        d.text((x,y),txt,font=font(n,italic),fill=color,anchor='lt')
    if i==0: tag,title,desc=p['country'],city,'Três paradas para o seu roteiro'
    elif i==4: tag,title,desc='Vai Voando','Vamos viajar?',f'Busque {city} no site e confira os pacotes com saída de São Paulo.'
    else:tag,title,desc=city,*p['tips'][2*i-2:2*i]
    label(' '.join(tag.upper()),838,29,'#ffbd00')
    label(title,907,122 if not i else 91)
    words=desc.split()
    for size in range(46,32,-1):
        lines=['']
        for w in words:
            t=(lines[-1]+' '+w).strip()
            if d.textlength(t,font=font(size,True))<=940:lines[-1]=t
            else:lines.append(w)
        if len(lines)<=2:break
    if len(lines)>2:raise ValueError('Texto longo')
    for j,line in enumerate(lines):label(line,1053+56*j,size,italic=True)
    d.line((65,1202,1015,1202),fill='#67708a')
    if i==4:label('www.vaivoandomoradadosol.com.br',1250,29,'#ffbd00',width=550)
    label('@vaivoando.moradadosol',1250,28,x=667 if i==4 else 367,width=345)
    return im
def photo(a):
    for url in dict.fromkeys([a.get('thumb'),a['url']]):
        if not url or not url.startswith(('https://upload.wikimedia.org/','https://thumb.wikimedia.org/')):continue
        try:
            raw=get(url)
            img=Image.open(io.BytesIO(raw))
            if img.format=='JPEG' and img.width>=750 and img.height>=620 and img.width*img.height<78000000:
                img.load()
                return img
        except Exception as e:
            print('Foto indisponível:',str(e)[:70],flush=True)
            if getattr(e,'code',0)==429:time.sleep(6)
    raise ValueError('Foto indisponível')
def caption(p):
    c=p['city'];t=p['tips']
    start=[f'Qual destas três paradas em {c} combina mais com você?',f'Vai conhecer {c}? Salve estas três ideias para montar seu roteiro.',f'Um dia livre em {c} e três lugares para escolher. Por onde você começaria?'][now.toordinal()%3]
    s=start+'\n\n'+'\n\n'.join('📍 '+t[i]+'\n'+t[i+1] for i in range(0,6,2))
    s+=f'\n\n✈️ Procure {c} em www.vaivoandomoradadosol.com.br e veja as opções com saída de São Paulo. Confira os itens incluídos em cada pacote e confirme as datas com a agência.\n\n#VaiVoando #MoradaDoSolViagens #'+c.replace(' ','')
    s+='\n\nFotos via Wikimedia Commons. Recortes e textos sobrepostos. Cada adaptação segue a licença indicada.\n'
    for i,a in enumerate(p['photos']):
        s+=f"{i+1}. {a['author']} · {a['license']} · {a['page']}\n"
    s+='\n'.join(sorted(set(a['licenseUrl'] for a in p['photos'])))
    if len(s)>2200:raise ValueError('Créditos excedem limite')
    return s
def main():
    folder=out/date
    if (folder/'post.json').exists():raise RuntimeError('Já existe material desta data')
    logo=Image.open('docs/marca/logo.png').convert('RGBA').resize((160,160),Image.Resampling.LANCZOS)
    options=select()
    print('Destinos elegíveis:',len(options),flush=True)
    for p,slug in options[:6]:
        try:
            print('Preparando',p['city'],flush=True)
            text=caption(p)
            images=[render(p,i,photo(a),logo) for i,a in enumerate(p['photos'])]
        except (ValueError,OSError) as e:
            print(e);continue
        folder.mkdir(exist_ok=True,parents=True)
        preview=Image.new('RGB',(1350,338))
        for i,im in enumerate(images):
            im.save(folder/f'0{i+1}.jpg',quality=92,optimize=True)
            preview.paste(im.resize((270,338)),(270*i,0))
        preview.save('previa.jpg',quality=90)
        meta=dict(account='vaivoando.moradadosol',date=date,slug=slug,destino=p['city'],country=p['country'],caption=text,link=host+'?destino='+urllib.parse.quote(key(p['city'])))
        (folder/'post.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
        return
    raise RuntimeError('Não há material válido para hoje')
if __name__=='__main__':main()