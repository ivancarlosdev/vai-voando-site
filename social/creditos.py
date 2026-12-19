import json,html as _h,unicodedata,urllib.parse
class html:
    @staticmethod
    def escape(t):return _h.escape(t,quote=False).replace('"','&quot;')
from pathlib import Path
base=Path(__file__).resolve().parent
def slug(t):return '-'.join(''.join(c for c in unicodedata.normalize('NFD',t.lower()) if not unicodedata.combining(c)).split())
def key(t):return ''.join(c for c in unicodedata.normalize('NFD',t.lower().strip()) if not unicodedata.combining(c))
def nome(page):return urllib.parse.unquote(page.rsplit('File:',1)[-1]).replace('_',' ')
def lic(p):
    t=html.escape(p['license'])
    return f'<a href="{html.escape(p["licenseUrl"])}">{t}</a>' if p.get('licenseUrl') else t
def gerar(destinos):
    d=sorted(destinos,key=lambda x:slug(x['city']))
    head=Path(base.parent/'docs/fotos/index.html').read_text(encoding='utf8').split('<nav>')[0]
    nav='<nav>'+''.join(f'<a href="#{slug(x["city"])}">{html.escape(x["city"])}</a>' for x in d)+'</nav>'
    secs=''.join(f'<section id="{slug(x["city"])}"><h2>{html.escape(x["city"])}</h2><ol>'+''.join(f'<li><a href="{html.escape(p["page"])}">{html.escape(nome(p["page"]))}</a><small>{html.escape(p["author"])} · {lic(p)}</small></li>' for p in x['photos'])+f'</ol><a href="/?destino={urllib.parse.quote(key(x["city"]))}">Consultar pacotes</a> · <a href="#topo">Outros destinos</a></section>' for x in d)
    return head+nav+secs+'</main></html>'
if __name__=='__main__':
    dest=json.load(open(base/'destinos.json',encoding='utf8'))
    (base.parent/'docs/fotos/index.html').write_text(gerar(dest),encoding='utf8')
