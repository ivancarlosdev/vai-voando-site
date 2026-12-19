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
def catalogo():
    catalog=json.loads(get(host+'ofertas.json'))
    age=(now-dt.datetime.fromisoformat(catalog['geradoEm'].replace('Z','+00:00'))).total_seconds()
    if not -900<age<129600: raise ValueError('Catálogo desatualizado')
    return catalog
ALIAS={'navegantes':'Balneário Camboriú','newark':'Nova York','campo grande':'Bonito','cancun':'Cancún'}
def nome_destino(p):
    import re
    d=re.sub(r'\s*\([A-Za-z]{3}\)\s*$','',p.get('destino') or '').strip()
    if not d:return ''
    if d.isupper():d=' '.join(w.lower() if w in ('DE','DO','DA','DOS','DAS','E') else w.capitalize() for w in d.split())
    k=key(d)
    if k=='porto alegre':
        txt=(p.get('nome','')+' '+' '.join(h.get('nome','') for o in p.get('origens',[]) for h in o.get('hoteis',[]))).lower()
        if 'gramado' in txt or 'canela' in txt:return 'Gramado'
    return ALIAS.get(k,d)
def pacotes(catalog):
    res=[]
    for p in catalog['pacotes']:
        if p.get('evento') or not p.get('slug') or not nome_destino(p):continue
        best=None
        for o in p['origens']:
            if not (o.get('iata') in ['GRU','CGH'] or o.get('cidade')=='São Paulo'):continue
            future=sorted(s for s in o['saidas'] if s[0]>date)
            hotels=[h for h in o.get('hoteis',[]) if isinstance(h.get('preco'),(int,float)) and h['preco']>0 and h.get('parcela')]
            if not future or not hotels:continue
            h=min(hotels,key=lambda h:h['preco'])
            if best and best['preco']<=h['preco']:continue
            ini,fim=(dt.date.fromisoformat(x) for x in future[0][:2])
            best=dict(slug=p['slug'],destino=nome_destino(p),categoria=p.get('categoria') or 'Nacional',capa=p.get('capa',''),nome=p.get('nome',''),
                preco=h['preco'],parcela=h['parcela'],taxas=o.get('taxas',''),hotel=h.get('nome',''),regime=h.get('regime',''),promo=h.get('promo',''),
                noites=(fim-ini).days,saidas=[dt.date.fromisoformat(x[0]).strftime('%d/%m/%y') for x in future[:3]],inclui=p.get('inclui',[]),
                origem=f"{o.get('cidade','São Paulo')} ({o['iata'].upper()})" if str(o.get('iata','')).isalpha() and len(o['iata'])==3 else o.get('cidade','São Paulo'))
        if best:res.append(best)
    return res
def historico():
    return [read(p) for p in sorted(out.glob('*/post.json'),reverse=True)]
def dia_de_ofertas():
    m=os.environ.get('MODO')
    if m in ('ofertas','dicas'):return m=='ofertas'
    return (now.date()-dt.date(2026,12,19)).days%2==0
def escolher_ofertas(catalog,n=5,janela=7):
    hist=historico()
    rec=lambda h,d:(now.date()-dt.date.fromisoformat(h['date'])).days<=d
    usados={s for h in hist if h.get('tipo')=='ofertas' and rec(h,30) for s in h.get('slugs',[])}
    semana={key(x) for h in hist for x in (h.get('destinos') or [h.get('destino','')]) if rec(h,janela)}
    cand=[o for o in pacotes(catalog) if o['slug'] not in usados and key(o['destino']) not in semana and o['capa']]
    teto={}
    for c in {o['categoria'] for o in cand}:
        v=sorted(o['preco'] for o in cand if o['categoria']==c);teto[c]=v[int(len(v)*.7)] if v else 0
    cand.sort(key=lambda o:(o['preco']>teto[o['categoria']],not o['promo'],hashlib.sha256((date+o['slug']).encode()).hexdigest()))
    quero={'Nacional':3,'Internacional':2};pick=[];dest=set()
    for o in cand:
        if len(pick)>=n:break
        if key(o['destino']) in dest or sum(x['categoria']==o['categoria'] for x in pick)>=quero.get(o['categoria'],n):continue
        pick.append(o);dest.add(key(o['destino']))
    return pick+[o for o in cand if o not in pick]
def select():
    catalog=catalogo()
    offers={}
    for o in pacotes(catalog):
        k=key(o['destino'])
        if k not in offers or o['preco']<offers[k]['preco']:offers[k]=o
    history=[h for h in historico() if h.get('tipo')!='ofertas']
    used={h['destino'] for h in history if (now.date()-dt.date.fromisoformat(h['date'])).days<=30}
    places=read(base/'destinos.json')
    last=history[0]['country']=='Brasil' if history else False
    places.sort(key=lambda p:((p['country']=='Brasil')==last, sum(h['destino']==p['city'] for h in history),hashlib.sha256((date+p['city']).encode()).hexdigest()))
    return [(p,offers[key(p['city'])]) for p in places if p['city'] not in used and key(p['city']) in offers]
def mfont(w,n):
    return ImageFont.truetype(str(base/'fonts'/f'Montserrat-{w}.ttf'),n)
def font(n,italic=False):
    if not italic:return mfont('ExtraBold',n)
    path='C:/Windows/Fonts/' if os.name=='nt' else '/usr/share/fonts/truetype/liberation2/'
    return ImageFont.truetype(path+((('georgiai' if italic else 'arialbd') if os.name=='nt' else ('LiberationSerif-Italic' if italic else 'LiberationSans-Bold'))+'.ttf'),n)
def brl(v):
    return 'R$ '+f'{v:,.0f}'.replace(',','.')
def tipo(o):
    t=' '.join(o['inclui']).lower()
    a='aére' in t or 'aere' in t
    h=any(w in t for w in ('hosped','noite','hotel'))
    return 'Aéreo + Hotel' if a and h else 'Aéreo' if a else 'Hotel' if h else 'Pacote'
def duracao(o):
    return f"{o['noites']+1} dias / {o['noites']} noites" if o['noites']>0 else ''
def itens(o):
    out=[]
    for t in o['inclui']:
        t=t.split('(')[0].split(':')[0].strip(' .-')
        l=t.lower()
        if t and len(t)<=46 and not l.startswith(('protect','passagem','hospedagem','noites de hosped','aéreo','aereo')):out.append(t)
    return out[:4]
def render(p,i,img,logo,o=None,fotos=()):
    city=p['city']
    im=ImageOps.fit(ImageOps.exif_transpose(img).convert('RGB'),(1080,1350),centering=(.5,.38))
    navy=(0,13,45)
    mask=Image.new('L',(1,1350))
    mask.putdata([int(249*min(1,max(0,(y-475)/680))**1.35) for y in range(1350)])
    im.paste(navy,(0,0,1080,1350),mask.resize(im.size))
    if not (o and i==0):im.paste(logo,(860,54),logo)
    d=ImageDraw.Draw(im)
    def label(txt,y,n,color='white',x=65,width=950,italic=False):
        while n>22 and d.textlength(txt,font=font(n,italic))>width:n-=1
        if d.textlength(txt,font=font(n,italic))>width: raise ValueError('Texto longo')
        d.text((x,y),txt,font=font(n,italic),fill=color,anchor='lt')
    if o:return vender(p,i,im,d,label,o,logo,fotos)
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
NAVY=(0,13,45);YEL='#ffbd00';RED='#e5322d'
def fit(d,txt,w,n,mn,weight='Black'):
    while n>mn and d.textlength(txt,font=mfont(weight,n))>w:n-=1
    return n
def wrap(d,txt,w,f):
    lines=['']
    for word in txt.split():
        t=(lines[-1]+' '+word).strip()
        if d.textlength(t,font=f)<=w or not lines[-1]:lines[-1]=t
        else:lines.append(word)
    return lines
def tracked(d,xy,txt,f,fill,track,anchor='m'):
    w=sum(d.textlength(c,font=f) for c in txt)+track*(len(txt)-1)
    x=xy[0]-w/2 if anchor=='m' else xy[0];y=xy[1]
    for c in txt:
        d.text((x,y),c,font=f,fill=fill,anchor='lt');x+=d.textlength(c,font=f)+track
def money(v):
    return 'R$'+f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')
def cover(img,size,c=(.5,.45)):
    return ImageOps.fit(ImageOps.exif_transpose(img).convert('RGB'),size,centering=c)
def polaroid(img,side,angle):
    ph=cover(img,(side,side),(.5,.5))
    fr=Image.new('RGB',(side+36,side+36),'white');fr.paste(ph,(18,18))
    sh=Image.new('RGBA',(fr.width+40,fr.height+40),(0,0,0,0))
    ImageDraw.Draw(sh).rectangle((26,30,fr.width+20,fr.height+24),fill=(0,0,0,110))
    from PIL import ImageFilter
    sh=sh.filter(ImageFilter.GaussianBlur(10))
    sh.paste(fr,(10,10))
    return sh.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
def flyer(p,im,o,logo,fotos):
    import re
    W,H=im.size;P=905
    top=Image.new('L',(1,H));top.putdata([int(205*max(0,1-y/430)**1.5) for y in range(H)])
    im.paste(NAVY,(0,0,W,H),top.resize((W,H)))
    d=ImageDraw.Draw(im)
    # linha de cima: PACOTE [CATEGORIA] ANOS
    anos=sorted({'20'+x[-2:] for x in o['saidas']}) or [str(now.year)]
    cat='NACIONAL' if p['country']=='Brasil' else 'INTERNACIONAL'
    parts=[('PACOTE ','white',None),(cat,NAVY,YEL),(' '+'/'.join(anos[:2]),'white',None)]
    n=46;f=mfont('Black',n)
    tw=sum(d.textlength(t,font=f)+(28 if bg else 0) for t,_,bg in parts);x=(W-tw)/2;y=62
    for t,fg,bg in parts:
        w=d.textlength(t,font=f)
        if bg:d.rectangle((x,y-4,x+w+28,y+n+8),fill=bg);x+=14
        d.text((x,y),t,font=f,fill=fg,anchor='lt');x+=w+(14 if bg else 0)
    # destino
    city=p['city'].upper()
    n=fit(d,city,1000,200,60);lines=[city]
    if n<130 and ' ' in city:
        ws=city.split();cut=min(range(1,len(ws)),key=lambda k:abs(len(' '.join(ws[:k]))-len(' '.join(ws[k:]))))
        lines=[' '.join(ws[:cut]),' '.join(ws[cut:])];n=min(fit(d,l,1000,160,60) for l in lines)
    y=122
    for l in lines:
        f=mfont('Black',n)
        d.text((W/2+5,y+6),l,font=f,fill=(0,6,25),anchor='mt');d.text((W/2,y),l,font=f,fill='white',anchor='mt');y+=int(n*.84)
    info='  |  '.join(x for x in ('Saindo de '+o['origem'],duracao(o)) if x).upper()
    f=mfont('Black',fit(d,info,860,34,20));w=d.textlength(info,font=f);y+=22
    d.rectangle((W/2-w/2-22,y,W/2+w/2+22,y+f.size+20),fill=YEL);d.text((W/2,y+f.size/2+10),info,font=f,fill=NAVY,anchor='mm')
    # polaroids das atrações
    extras=[f for f in fotos[1:4] if f is not None][:2]
    spots=[((365,505),-6),((660,470),5)]
    for img,((px,py),ang) in zip(extras,spots):
        pol=polaroid(img,320,ang);im.paste(pol,(px,py),pol)
    # painel
    pan=Image.new('RGB',(W,H-P));pd=ImageDraw.Draw(pan)
    for xx in range(W):
        t=xx/W;pd.line((xx,0,xx,H-P),fill=(int(14+18*t),int(58+44*t),int(128+56*t)))
    im.paste(pan,(0,P));d=ImageDraw.Draw(im)
    d.rectangle((0,1218,W,H),fill=(14,22,58))
    # preço (esquerda)
    C=215;y=972
    d.text((C,y),'a partir de:',font=mfont('SemiBold',28),fill='white',anchor='mt')
    whole,cents=money(o['preco']).split(',')
    n=fit(d,whole+',00',380,96,44);fw,fc=mfont('Black',n),mfont('Black',int(n*.46))
    w=d.textlength(whole,font=fw)+4+d.textlength(','+cents,font=fc);x=C-w/2;bl=y+40+int(n*.78)
    d.text((x,bl),whole,font=fw,fill=YEL,anchor='ls');d.text((x+d.textlength(whole,font=fw)+4,bl),','+cents,font=fc,fill=YEL,anchor='ls')
    y=bl+14
    m=re.match(r'(\d+)\s*x\s*de\s*R\$\s*([\d\.,]+)',o['parcela'],re.I)
    if m:
        v=float(m.group(2).replace('.','').replace(',','.'))
        parts=[('Ou ','SemiBold',30),(m.group(1)+'x','Black',40),(' de ','SemiBold',30),(money(v),'Black',40)]
        k=1.0
        while sum(d.textlength(t,font=mfont(w_,int(z*k))) for t,w_,z in parts)>390 and k>.6:k-=.03
        tw=sum(d.textlength(t,font=mfont(w_,int(z*k))) for t,w_,z in parts);x=C-tw/2;bl=y+int(44*k)
        for t,w_,z in parts:
            f=mfont(w_,int(z*k));d.text((x,bl),t,font=f,fill='white',anchor='ls');x+=d.textlength(t,font=f)
        y=bl+12
    d.text((C,y),'por pessoa + taxas',font=mfont('SemiBold',24),fill='white',anchor='mt')
    # condições (direita)
    L,CW,yy=420,620,930
    def head(t):
        nonlocal yy
        d.text((L,yy),t,font=mfont('Black',32),fill=YEL,anchor='lt');yy+=40
    def para(t,w='Medium',n=23):
        nonlocal yy
        f=mfont(w,n)
        for l in wrap(d,t,CW,f):d.text((L,yy),l,font=f,fill='white',anchor='lt');yy+=int(n*1.22)
        yy+=8
    allinc=[x.split('(')[0].split(':')[0].strip(' .-') for x in o['inclui']]
    transfer=any(x.lower().startswith(('transfer','tranfer','traslado')) for x in allinc)
    import re as _re
    allinc=[_re.sub(r'^[\d\s,.)-]+','',x.split('. ')[0].split(' - R$')[0]).strip(' .-') for x in allinc]
    passeios=[x for x in allinc if x and len(x)<=60 and not x.lower().startswith(('protect','passagem','hospedagem','noites de hosped','aéreo','aereo','transfer','tranfer','traslado','cobertura','bilhete','voo','atenção','atencao','obs','importante','taxa','seguro'))][:4]
    while len(passeios)>1 and len(wrap(d,', '.join(passeios)+'.',CW,mfont('Medium',23)))>2:passeios.pop()
    if passeios:head('PASSEIOS INCLUSOS:' if len(passeios)>1 else 'INCLUI:');para(', '.join(passeios)+'.')
    if o['hotel']:
        head('HOSPEDAGEM')
        para((f"{o['noites']} noites em " if o['noites']>0 else '')+o['hotel'],'Bold')
        if o['regime'] and o['regime'] not in ('unique','Só hospedagem'):yy-=8;para('com '+o['regime'].lower())
    if transfer:head('TRANSFER IN / OUT');yy+=4
    if o['taxas'] and yy<1192:
        f1,f2=mfont('Black',22),mfont('Bold',22)
        d.text((L,yy),'NÃO INCLUI:',font=f1,fill=YEL,anchor='lt')
        d.text((L+d.textlength('NÃO INCLUI: ',font=f1),yy),f"Taxas de embarque ({o['taxas']}).",font=f2,fill='white',anchor='lt')
    # faixa final
    lg=logo.resize((108,108),Image.Resampling.LANCZOS);im.paste(lg,(34,1230),lg)
    CX=(160+W-30)/2
    t='RESERVE PELO WHATSAPP (16) 99142-0330'
    d.text((CX,1244),t,font=mfont('Black',fit(d,t,W-200,40,24)),fill='white',anchor='mt')
    t='@vaivoando.moradadosol  |  Valores sujeitos a alteração e à disponibilidade'
    d.text((CX,1302),t,font=mfont('SemiBold',fit(d,t,W-200,22,14,'SemiBold')),fill='#c9cfdd',anchor='mt')
    return im
def pill(d,xy,txt,n,bg,fg,anchor='l'):
    f=font(n);w=d.textlength(txt,font=f);x,y=xy
    if anchor=='r':x-=w+44
    d.rounded_rectangle((x,y,x+w+44,y+n+26),radius=(n+26)//2,fill=bg)
    d.text((x+22,y+13),txt,font=f,fill=fg,anchor='lt')
def vender(p,i,im,d,label,o,logo,fotos=()):
    city=p['city'];yellow='#ffbd00'
    def rodape(site=False):
        d.line((65,1202,1015,1202),fill='#67708a')
        if site:label('www.vaivoandomoradadosol.com.br',1250,29,yellow,width=550)
        label('@vaivoando.moradadosol',1250,28,x=667 if site else 367,width=345)
    if i==0:
        return flyer(p,im,o,logo,fotos)
    if False:
        if o['promo']:pill(d,(65,138),o['promo'].upper(),28,'#e5322d','white')
        info=' · '.join(x for x in ('Saindo de '+o['origem'],duracao(o)) if x)
        label(info.upper(),700,27,yellow)
        label(city,752,118)
        label('a partir de',905,36,'white',italic=True)
        label(o['parcela'],950,104,yellow)
        label(f"ou {brl(o['preco'])} por pessoa + taxas",1078,38,'white',italic=True)
        rodape();return im
    if i<4:
        tag,title,desc=city,*p['tips'][2*i-2:2*i]
        pill(d,(65,62),'PACOTE A PARTIR DE '+o['parcela'].upper(),27,yellow,(0,13,45))
        label(' '.join(tag.upper()),838,29,yellow)
        label(title,907,91)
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
        rodape();return im
    shade=Image.new('RGB',im.size,(0,13,45))
    im.paste(Image.blend(im,shade,.72));im.paste(logo,(860,54),logo);d=ImageDraw.Draw(im)
    def lab(txt,y,n,color='white',x=65,width=950,italic=False):
        while n>20 and d.textlength(txt,font=font(n,italic))>width:n-=1
        d.text((x,y),txt,font=font(n,italic),fill=color,anchor='lt')
    lab(' '.join(('Pacote '+city).upper()),70,29,yellow,width=760)
    lab(o['nome'] or tipo(o),118,64,width=760)
    y=232
    for t in [tipo(o)+(' · '+duracao(o) if duracao(o) else '')]+itens(o):
        d.ellipse((68,y+12,88,y+32),fill=yellow);lab(t,y,38,x=110,width=900);y+=62
    y+=14
    if o['hotel']:lab('Hotel: '+o['hotel']+(' · '+o['regime'] if o['regime'] else ''),y,32,'#c9cfdd',italic=True);y+=50
    lab('Próximas saídas: '+'  ·  '.join(o['saidas']),y,32,'#c9cfdd',italic=True)
    lab('a partir de',780,36,italic=True)
    lab(o['parcela'],824,110,yellow)
    lab(f"ou {brl(o['preco'])} por pessoa"+(f" + {o['taxas']} de taxas de embarque" if o['taxas'] else ' + taxas'),958,34)
    d.rounded_rectangle((65,1032,1015,1132),radius=50,fill=yellow)
    cta='Chame no WhatsApp (16) 99142-0330';n=42
    while d.textlength(cta,font=font(n))>880:n-=1
    d.text((540,1082),cta,font=font(n),fill=(0,13,45),anchor='mm')
    lab('Valores por pessoa, sujeitos a alteração e à disponibilidade.',1150,25,'#9aa3b8',italic=True)
    rodape(True);return im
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
def caption(p,o=None):
    if o:
        c=p['city'];t=p['tips']
        s=f"✈️ {c} a partir de {o['parcela']}"+(f" · {o['promo']}" if o['promo'] else '')+f"\n{tipo(o)} saindo de {o['origem']}"+(f" · {duracao(o)}" if duracao(o) else '')
        s+='\n\n'+'\n\n'.join('📍 '+t[i]+'\n'+t[i+1] for i in range(0,6,2))
        s+=f"\n\n💰 A partir de {o['parcela']} ou {brl(o['preco'])} por pessoa"+(f" + {o['taxas']} de taxas de embarque" if o['taxas'] else ' + taxas')
        if o['hotel']:s+=f"\n🏨 {o['hotel']}"+(f" · {o['regime']}" if o['regime'] else '')
        if o['saidas']:s+='\n🗓️ Próximas saídas: '+', '.join(o['saidas'])
        inc=itens(o)
        if inc:s+='\n✅ Inclui: '+'; '.join(inc)
        s+=f"\n\n💬 Comente QUERO ou chame no WhatsApp (16) 99142-0330\n🔗 www.vaivoandomoradadosol.com.br/?destino={urllib.parse.quote(key(c))}"
        s+='\n\nValores por pessoa, sujeitos a alteração e à disponibilidade.\n\n#VaiVoando #MoradaDoSolViagens #Araraquara #'+c.replace(' ','')
        if len(s)>2200:raise ValueError('Legenda excede limite')
        return s
    return caption_dicas(p)
def caption_ofertas(lista):
    nums=['1️⃣','2️⃣','3️⃣','4️⃣','5️⃣']
    s='✈️ 5 oportunidades para viajar saindo de São Paulo\nArraste para o lado e veja os valores 👉'
    for n,o in zip(nums,lista):
        s+=f"\n\n{n} {o['destino']}"+(f" · {duracao(o)}" if duracao(o) else '')+f" · {tipo(o)}"
        s+=f"\na partir de {o['parcela']} ou {brl(o['preco'])} por pessoa + taxas"+(f" · {o['promo'].upper()}" if o['promo'] else '')
    s+='\n\n💬 Comente o número da oferta que você quer ou chame no WhatsApp (16) 99142-0330'
    s+='\n🔗 www.vaivoandomoradadosol.com.br'
    s+='\n\nValores por pessoa, sujeitos a alteração e à disponibilidade. Taxas de embarque não incluídas.'
    s+='\n\n#VaiVoando #MoradaDoSolViagens #Araraquara #PacotesDeViagem '+' '.join('#'+o['destino'].replace(' ','') for o in lista)
    if len(s)>2200:raise ValueError('Legenda excede limite')
    return s
def caption_dicas(p):
    c=p['city'];t=p['tips']
    start=[f'Qual destas três paradas em {c} combina mais com você?',f'Vai conhecer {c}? Salve estas três ideias para montar seu roteiro.',f'Um dia livre em {c} e três lugares para escolher. Por onde você começaria?'][now.toordinal()%3]
    s=start+'\n\n'+'\n\n'.join('📍 '+t[i]+'\n'+t[i+1] for i in range(0,6,2))
    s+=f'\n\n✈️ Veja os pacotes para {c} com saída de São Paulo. Confira os itens incluídos e confirme as datas com a agência.\nwww.vaivoandomoradadosol.com.br/?destino={urllib.parse.quote(key(c))}\n\n#VaiVoando #MoradaDoSolViagens #'+c.replace(' ','')
    if len(s)>2200:raise ValueError('Legenda excede limite')
    return s
def selo(d,txt,maxw,n=34,mn=22):
    t=txt.split('(')[0].strip(' -:').upper()
    while n>mn and d.textlength(t,font=mfont('Black',n))>maxw:n-=1
    f=mfont('Black',n)
    while d.textlength(t,font=f)>maxw and ' ' in t:t=t[:t.rfind(' ')].rstrip(' ,-:')+'…'
    return t,f
def preco_central(d,C,y,o,maxw,big,cor=YEL):
    import re
    d.text((C,y),'a partir de:',font=mfont('SemiBold',int(big*.3)),fill='white',anchor='mt')
    whole,cents=money(o['preco']).split(',')
    n=fit(d,whole+',00',maxw,big,40);fw,fc=mfont('Black',n),mfont('Black',int(n*.45))
    w=d.textlength(whole,font=fw)+4+d.textlength(','+cents,font=fc);x=C-w/2;bl=y+int(big*.42)+int(n*.78)
    d.text((x,bl),whole,font=fw,fill=cor,anchor='ls');d.text((x+d.textlength(whole,font=fw)+4,bl),','+cents,font=fc,fill=cor,anchor='ls')
    y=bl+16
    m=re.match(r'(\d+)\s*x\s*de\s*R\$\s*([\d\.,]+)',o['parcela'],re.I)
    if m:
        v=float(m.group(2).replace('.','').replace(',','.'))
        parts=[('Ou ','SemiBold',.36),(m.group(1)+'x','Black',.46),(' de ','SemiBold',.36),(money(v),'Black',.46)]
        k=big
        while sum(d.textlength(t,font=mfont(w_,int(z*k))) for t,w_,z in parts)>maxw and k>40:k-=2
        tw=sum(d.textlength(t,font=mfont(w_,int(z*k))) for t,w_,z in parts);x=C-tw/2;bl=y+int(.5*k)
        for t,w_,z in parts:
            f=mfont(w_,int(z*k));d.text((x,bl),t,font=f,fill='white',anchor='ls');x+=d.textlength(t,font=f)
        y=bl+14
    d.text((C,y),'por pessoa + taxas',font=mfont('SemiBold',int(big*.26)),fill='white',anchor='mt')
    return y+int(big*.26)+10
def gradiente(im,y0,y1,alpha,reverse=False):
    W,H=im.size;m=Image.new('L',(1,H))
    if reverse:m.putdata([int(alpha*max(0,min(1,(y1-y)/(y1-y0)))**1.4) if y<y1 else 0 for y in range(H)])
    else:m.putdata([int(alpha*max(0,min(1,(y-y0)/(y1-y0)))**1.2) for y in range(H)])
    im.paste(NAVY,(0,0,W,H),m.resize((W,H)))
def cabecalho_destino(d,W,p,o,y):
    anos=sorted({'20'+x[-2:] for x in o['saidas']}) or [str(now.year)]
    cat='NACIONAL' if p['country']=='Brasil' else 'INTERNACIONAL'
    parts=[('PACOTE ','white',None),(cat,NAVY,YEL),(' '+'/'.join(anos[:2]),'white',None)]
    f=mfont('Black',46);tw=sum(d.textlength(t,font=f)+(28 if bg else 0) for t,_,bg in parts);x=(W-tw)/2
    for t,fg,bg in parts:
        w=d.textlength(t,font=f)
        if bg:d.rectangle((x,y-4,x+w+28,y+54),fill=bg);x+=14
        d.text((x,y),t,font=f,fill=fg,anchor='lt');x+=w+(14 if bg else 0)
    y+=66;city=p['city'].upper();n=fit(d,city,1000,210,60);lines=[city]
    if n<130 and ' ' in city:
        ws=city.split();cut=min(range(1,len(ws)),key=lambda k:abs(len(' '.join(ws[:k]))-len(' '.join(ws[k:]))))
        lines=[' '.join(ws[:cut]),' '.join(ws[cut:])];n=min(fit(d,l,1000,170,60) for l in lines)
    for l in lines:
        f=mfont('Black',n);d.text((W/2+5,y+6),l,font=f,fill=(0,6,25),anchor='mt');d.text((W/2,y),l,font=f,fill='white',anchor='mt');y+=int(n*.84)
    info='  |  '.join(x for x in ('Saindo de '+o['origem'],duracao(o)) if x).upper()
    f=mfont('Black',fit(d,info,880,34,20));w=d.textlength(info,font=f);y+=24
    d.rectangle((W/2-w/2-22,y,W/2+w/2+22,y+f.size+20),fill=YEL);d.text((W/2,y+f.size/2+10),info,font=f,fill=NAVY,anchor='mm')
    return y+f.size+20
def story_oferta(p,o,fotos):
    W,H=1080,1920
    im=cover(fotos[0],(W,H),(.5,.38));gradiente(im,0,760,215,True)
    d=ImageDraw.Draw(im)
    yb=cabecalho_destino(d,W,p,o,236)
    if o['saidas']:
        t='PRÓXIMAS SAÍDAS:  '+'  |  '.join(o['saidas'][:3])
        f=mfont('ExtraBold',fit(d,t,960,32,20,'ExtraBold'))
        d.text((W/2+3,yb+20),t,font=f,fill=(0,6,25),anchor='mt');d.text((W/2,yb+17),t,font=f,fill='white',anchor='mt')
        yb+=17+f.size
    extras=[f for f in fotos[1:4] if f is not None][:2]
    top=max(yb+26,660)
    pols=[]
    if extras:
        spots=[((200,top+18),-6),((600,top),5)] if len(extras)>1 else [((400,top),-3)]
        pols=[(polaroid(img,250,ang),px,py) for img,((px,py),ang) in zip(extras,spots)]
    P=1040
    pan=Image.new('RGB',(W,H-P));pd=ImageDraw.Draw(pan)
    for yy in range(H-P):
        t=yy/(H-P);pd.line((0,yy,W,yy),fill=(int(18-8*t),int(70-40*t),int(160-80*t)))
    im.paste(pan,(0,P))
    fundo=P+28
    for pol,px,py in pols:im.paste(pol,(px,py),pol);fundo=max(fundo,py+pol.height-14)
    d=ImageDraw.Draw(im)
    y=fundo
    if o['promo']:
        t,f=selo(d,o['promo'],900,32)
        w=d.textlength(t,font=f)
        d.rectangle((W/2-w/2-24,y,W/2+w/2+24,y+52),fill=RED);d.text((W/2,y+26),t,font=f,fill='white',anchor='mm');y+=66
    y=preco_central(d,W/2,y,o,900,90)+8
    d.line((140,y,940,y),fill=(255,255,255,90),width=2);y+=14
    linhas=[]
    if o['hotel']:linhas.append(('HOSPEDAGEM: ',(f"{o['noites']} noites em " if o['noites']>0 else '')+o['hotel']+(' · '+o['regime'].lower() if o['regime'] and o['regime'] not in ('unique','Só hospedagem') else '')))
    inc=itens(o)
    if inc:linhas.append(('INCLUI: ',', '.join(inc[:3])))
    for lab,txt in linhas:
        n=28
        while n>21 and d.textlength(lab,font=mfont('Black',n))+d.textlength(txt,font=mfont('SemiBold',n))>940:n-=1
        f1,f2=mfont('Black',n),mfont('SemiBold',n)
        while d.textlength(lab,font=f1)+d.textlength(txt,font=f2)>940 and len(txt)>10:txt=txt[:txt.rfind(' ',0,len(txt)-1)].rstrip(' ,·-')+'…'
        w=d.textlength(lab,font=f1)+d.textlength(txt,font=f2);x=W/2-w/2
        d.text((x,y),lab,font=f1,fill=YEL,anchor='lt');d.text((x+d.textlength(lab,font=f1),y),txt,font=f2,fill='white',anchor='lt');y+=n+12
    yb=y+10
    d.rounded_rectangle((90,yb,990,yb+76),radius=38,fill=YEL)
    t='RESERVE: WHATSAPP (16) 99142-0330'
    d.text((W/2,yb+38),t,font=mfont('Black',fit(d,t,820,38,24)),fill=NAVY,anchor='mm')
    return im
def story_dica(p,i,foto,o):
    W,H=1080,1920
    im=cover(foto,(W,H),(.5,.42));gradiente(im,0,420,170,True);gradiente(im,780,1320,240)
    d=ImageDraw.Draw(im);city=p['city']
    t=('DICA DE VIAGEM' if i else 'ROTEIRO')+'  |  '+city.upper();f=mfont('Black',30);w=d.textlength(t,font=f)
    d.rectangle((W/2-w/2-24,236,W/2+w/2+24,292),fill=YEL);d.text((W/2,264),t,font=f,fill=NAVY,anchor='mm')
    if i==0:tag,title,desc=p['country'].upper(),city,'3 paradas imperdíveis. Acompanhe nos próximos Stories.'
    else:tag,title,desc=f'PARADA {i} DE 3',*p['tips'][2*i-2:2*i]
    y=1030
    tracked(d,(70,y),tag,mfont('ExtraBold',28),YEL,5,anchor='l');y+=50
    n=fit(d,title,940,120,60);f=mfont('Black',n)
    for l in wrap(d,title,940,f)[:2]:d.text((70,y),l,font=f,fill='white',anchor='lt');y+=int(n*1.05)
    y+=10;fi=font(44,True)
    for l in wrap(d,desc,940,fi)[:3]:d.text((70,y),l,font=fi,fill='white',anchor='lt');y+=56
    if o:
        y=y+24;t='Pacote a partir de '+o['parcela'];f=mfont('Black',34);w=d.textlength(t,font=f)
        d.rounded_rectangle((70,y,70+w+48,y+64),radius=32,fill=YEL);d.text((94,y+32),t,font=f,fill=NAVY,anchor='lm');y+=84
    d.text((70,y+6),'Responda este Story ou chame no WhatsApp (16) 99142-0330',font=mfont('Bold',fit(d,'Responda este Story ou chame no WhatsApp (16) 99142-0330',940,30,20,'Bold')),fill='white',anchor='lt')
    return im
def salvar(folder,images,meta,stories=()):
    folder.mkdir(exist_ok=True,parents=True)
    preview=Image.new('RGB',(1350,338))
    for i,im in enumerate(images):
        im.save(folder/f'0{i+1}.jpg',quality=92,optimize=True)
        preview.paste(im.resize((270,338)),(270*i,0))
    preview.save('previa.jpg',quality=90)
    for i,im in enumerate(stories):
        im.save(folder/f'story_0{i+1}.jpg',quality=90,optimize=True)
    meta['stories']=len(stories)
    (folder/'post.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
def fotos_oferta(o):
    places={key(x['city']):x for x in read(base/'destinos.json')}
    cur=places.get(key(o['destino']))
    fotos=[]
    if cur:
        for a in cur['photos'][:3]:
            try:fotos.append(photo(a))
            except ValueError:fotos.append(None)
    if not fotos or fotos[0] is None:
        img=Image.open(io.BytesIO(get(host+o['capa'])));img.load()
        fotos=[img]+fotos[1:]
    return fotos,dict(city=o['destino'],country='Brasil' if o['categoria']=='Nacional' else 'Exterior')
def flyer_oferta(o,logo,fotos=None):
    if fotos is None:fotos,p=fotos_oferta(o)
    else:p=dict(city=o['destino'],country='Brasil' if o['categoria']=='Nacional' else 'Exterior')
    return flyer(p,cover(fotos[0],(1080,1350)),o,logo,fotos)
def main():
    folder=out/date
    if (folder/'post.json').exists():raise RuntimeError('Já existe material desta data')
    logo=Image.open('docs/marca/logo.png').convert('RGBA').resize((160,160),Image.Resampling.LANCZOS)
    if dia_de_ofertas():
        catalog=catalogo();lista=[];images=[];stories=[]
        print('Dia de ofertas',flush=True)
        for o in escolher_ofertas(catalog)+escolher_ofertas(catalog,janela=3):
            if len(lista)==5:break
            if o['slug'] in {x['slug'] for x in lista}:continue
            if key(o['destino']) in {key(x['destino']) for x in lista}:continue
            try:
                print('Preparando',o['destino'],o['parcela'],flush=True)
                fotos,pp=fotos_oferta(o)
                images.append(flyer_oferta(o,logo,fotos));stories.append(story_oferta(pp,o,fotos));lista.append(o)
            except (ValueError,OSError) as e:print(e)
        if len(lista)<5:print('Ofertas insuficientes; publicando dicas',flush=True)
        else:
          meta=dict(account='vaivoando.moradadosol',date=date,tipo='ofertas',slug=lista[0]['slug'],slugs=[o['slug'] for o in lista],
              destino=lista[0]['destino'],destinos=[o['destino'] for o in lista],country='Brasil' if lista[0]['categoria']=='Nacional' else 'Exterior',
              caption=caption_ofertas(lista),ofertas=[{k:o[k] for k in ('slug','destino','preco','parcela','taxas','hotel','saidas')} for o in lista],link=host)
          salvar(folder,images,meta,stories);return
    options=select()
    print('Destinos elegíveis:',len(options),flush=True)
    for p,o in options[:6]:
        try:
            print('Preparando',p['city'],flush=True)
            text=caption(p)
            fotos=[photo(a) for a in p['photos']]
            images=[render(p,i,f,logo) for i,f in enumerate(fotos)]
        except (ValueError,OSError) as e:
            print(e);continue
        meta=dict(account='vaivoando.moradadosol',date=date,tipo='dicas',slug=o['slug'],destino=p['city'],country=p['country'],caption=text,link=host+'?destino='+urllib.parse.quote(key(p['city'])))
        st=[story_dica(p,i,fotos[i],o) for i in range(4)]
        try:
            fo,pp=fotos_oferta(o);st.append(story_oferta(pp,o,fo))
        except (ValueError,OSError) as e:print('Story de oferta indisponível:',e);st.append(story_dica(p,0,fotos[4],o))
        salvar(folder,images,meta,st);return
    raise RuntimeError('Não há material válido para hoje')
if __name__=='__main__':main()