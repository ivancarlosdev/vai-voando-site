import fs from 'node:fs'
import {setTimeout as wait} from 'node:timers/promises'
const id='17841471391169991', user='vaivoando.moradadosol'
const day=t=>new Date(t).toLocaleDateString('sv-SE',{timeZone:'America/Sao_Paulo'})
const today=day(Date.now()), dir='instagram/'+today
const check=(ok,msg)=>{if(!ok)throw Error(msg)}
const file=dir+'/post.json'
if(!fs.existsSync(file)){console.log('Sem material para hoje');process.exit(0)}
const {date,caption,slug,account}=JSON.parse(fs.readFileSync(file,'utf8'))
check(date===today&&account===user&&typeof caption==='string'&&caption.trim().length>=30&&caption.length<=2200&&typeof slug==='string','Dados inválidos')
const catalog=await (await fetch('https://www.vaivoandomoradadosol.com.br/ofertas.json',{signal:AbortSignal.timeout(20000)})).json()
check(Math.abs(Date.now()-Date.parse(catalog.geradoEm))<36*3600000&&catalog.pacotes.some(p=>p.slug===slug&&p.origens.some(o=>(['GRU','CGH'].includes(o.iata)||o.cidade==='São Paulo')&&o.saidas.some(s=>s[0]>today))),'Pacote ou catálogo inválido')
const root='https://graph.facebook.com/v25.0/'
async function graph(path,data){
 const r=await fetch(root+path,{redirect:'error',signal:AbortSignal.timeout(30000),headers:{Authorization:'Bearer '+process.env.META_TOKEN},...(data?{method:'POST',body:new URLSearchParams(data)}:{})})
 const obj=await r.json()
 check(r.ok,'Meta HTTP '+r.status+' código '+Number(obj.error?.code)+' subcódigo '+Number(obj.error?.error_subcode))
 return obj
}
const profile=await graph(id+'?fields=id,username')
check(profile.id===id&&profile.username===user,'Perfil incorreto')
async function guard(){
 const recent=await graph(id+'/media?fields=timestamp,caption&limit=50')
 check(Array.isArray(recent.data)&&!recent.data.some(p=>day(p.timestamp)===today||p.caption===caption),'Já existe post de hoje ou legenda repetida')
 check(day(Date.now())===today,'Data mudou')
}
if(process.env.DRY_RUN==='yes'){
 const history=await graph(id+'/media?fields=timestamp,caption&limit=50')
 check(Array.isArray(history.data),'Sem acesso ao histórico')
 await graph(id+'/content_publishing_limit?fields=quota_usage')
 console.log('Perfil, histórico, catálogo e cota validados. Sem publicação.')
 process.exit(0)
}
await guard()
const urls=[]
for(let i=1;i<=5;i++){
 const path=dir+'/0'+i+'.jpg'
 const bytes=fs.readFileSync(path)
 check(bytes.length<8000000&&bytes.readUInt16BE(0)===65496,'JPEG inválido')
 const url='https://raw.githubusercontent.com/ivancarlosdev/vai-voando-site/'+process.env.MEDIA_SHA+'/'+path
 let r
 for(let tries=0;tries<5;tries++){
  r=await fetch(url,{signal:AbortSignal.timeout(20000)})
  if(r.ok)break
  await wait(6000)
 }
 check(r.ok&&r.headers.get('content-type')?.startsWith('image/jpeg')&&bytes.equals(Buffer.from(await r.arrayBuffer())),'Imagem pública indisponível')
 urls.push(url)
}
async function container(data){
 const res=await graph(id+'/media',data)
 check(/^\d+$/.test(res.id),'Sem ID')
 for(let i=0;i<24;i++){
  await wait(5000)
  const s=await graph(res.id+'?fields=status_code')
  if(s.status_code==='FINISHED')return res.id
  check(s.status_code==='IN_PROGRESS','Falha ao preparar mídia')
 }
 throw Error('Tempo esgotado')
}
const children=[]
for(const image_url of urls)children.push(await container({image_url,is_carousel_item:'true'}))
const creation_id=await container({media_type:'CAROUSEL',children:children.join(','),caption})
await guard()
const post=await graph(id+'/media_publish',{creation_id})
check(/^\d+$/.test(post.id),'Verificar publicação antes de repetir')
console.log('Publicado',post.id)
const result=await graph(post.id+'?fields=permalink')
console.log(result.permalink)
