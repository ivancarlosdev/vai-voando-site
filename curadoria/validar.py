import json,importlib.util,sys
from PIL import Image
spec=importlib.util.spec_from_file_location('gerar','social/gerar.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
novos=sys.argv[1].split(',')
logo=Image.open('docs/marca/logo.png').convert('RGBA').resize((160,160))
dest={x['city']:x for x in json.load(open('social/destinos.json',encoding='utf8'))}
falhas=0
for c in novos:
    p=dest[c];ims=[]
    for i,a in enumerate(p['photos']):
        try:ims.append(g.render(p,i,g.photo(a),logo))
        except Exception as e:print('FALHA',c,i,e);falhas+=1;ims.append(Image.new('RGB',(1080,1350),'red'))
    s=Image.new('RGB',(5*270,338))
    for i,im in enumerate(ims):s.paste(im.resize((270,338)),(270*i,0))
    s.save(f'curadoria/out/valida_{c}.jpg',quality=85);print('ok',c,flush=True)
print('falhas',falhas)
# rev 2
