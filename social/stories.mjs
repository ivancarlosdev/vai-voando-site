import fs from 'node:fs'
import {setTimeout as wait} from 'node:timers/promises'
const id='17841471391169991', user='vaivoando.moradadosol'
const tz='America/Sao_Paulo'
const day=t=>new Date(t).toLocaleDateString('sv-SE',{timeZone:tz})
const hour=Number(new Date().toLocaleString('en-US',{timeZone:tz,hour:'numeric',hourCycle:'h23'}))
const today=day(Date.now()), dir='instagram/'+today
const INTERVALO=150*60000
const check=(ok,msg)=>{if(!ok)throw Error(msg)}
if(process.env.DRY_RUN!=='yes'&&(hour<9||hour>=23)){console.log('Fora do horário de Stories');process.exit(0)}
const root='https://graph.facebook.com/v25.0/'
async function graph(path,data){
 const r=await fetch(root+path,{redirect:'error',signal:AbortSignal.timeout(30000),headers:{Authorization:'Bearer '+process.env.META_TOKEN},...(data?{method:'POST',body:new URLSearchParams(data)}:{})})
 const obj=await r.json()
 check(r.ok,'Meta HTTP '+r.status+' código '+Number(obj.error?.code)+' subcódigo '+Number(obj.error?.error_subcode))
 return obj
}
const profile=await graph(id+'?fields=id,username')
check(profile.id===id&&profile.username===user,'Perfil incorreto')
async function hoje(){
 const st=await graph(id+'/stories?fields=id,timestamp&limit=50')
 check(Array.isArray(st.data),'Sem acesso aos Stories')
 return st.data.filter(s=>day(s.timestamp)===today).map(s=>Date.parse(s.timestamp)).sort((a,b)=>a-b)
}
const visiveis=await hoje()
console.log('Acesso aos Stories confirmado. Stories no ar hoje (inclui manuais):',visiveis.length)
const file=dir+'/post.json'
if(!fs.existsSync(file)){console.log('Sem material para hoje');process.exit(0)}
const meta=JSON.parse(fs.readFileSync(file,'utf8'))
check(meta.date===today&&meta.account===user,'Dados inválidos')
const total=Number(meta.stories)||0
if(!total){console.log('Material de hoje sem Stories');process.exit(0)}
check(total<=5,'Stories demais')
const logFile='stories-log/'+today+'.json'
const log=fs.existsSync(logFile)?JSON.parse(fs.readFileSync(logFile,'utf8')):[]
check(Array.isArray(log),'Registro inválido')
const feitos=log.map(x=>Date.parse(x.at)).sort((a,b)=>a-b)
console.log('Stories automáticos hoje:',feitos.length,'de',total)
if(feitos.length>=total){console.log('Stories de hoje concluídos');process.exit(0)}
if(feitos.length&&Date.now()-feitos.at(-1)<INTERVALO){console.log('Aguardando intervalo entre Stories');process.exit(0)}
const n=feitos.length+1, path=dir+'/story_0'+n+'.jpg'
const bytes=fs.readFileSync(path)
check(bytes.length<8000000&&bytes.readUInt16BE(0)===65496,'JPEG inválido')
const url='https://raw.githubusercontent.com/ivancarlosdev/vai-voando-site/'+process.env.MEDIA_SHA+'/'+path
const r=await fetch(url,{signal:AbortSignal.timeout(20000)})
check(r.ok&&r.headers.get('content-type')?.startsWith('image/jpeg')&&bytes.equals(Buffer.from(await r.arrayBuffer())),'Imagem pública indisponível')
if(process.env.DRY_RUN==='yes'){console.log('Próximo Story validado:',path,'Sem publicação.');process.exit(0)}
const c=await graph(id+'/media',{image_url:url,media_type:'STORIES'})
check(/^\d+$/.test(c.id),'Sem ID')
let pronto=false
for(let i=0;i<24&&!pronto;i++){
 await wait(5000)
 const s=await graph(c.id+'?fields=status_code')
 if(s.status_code==='FINISHED')pronto=true
 else check(s.status_code==='IN_PROGRESS','Falha ao preparar mídia')
}
check(pronto,'Tempo esgotado')
const post=await graph(id+'/media_publish',{creation_id:c.id})
check(/^\d+$/.test(post.id),'Verificar publicação antes de repetir')
log.push({n,id:post.id,at:new Date().toISOString()})
fs.mkdirSync('stories-log',{recursive:true})
fs.writeFileSync(logFile,JSON.stringify(log,null,1))
fs.writeFileSync(process.env.GITHUB_ENV||'/dev/null','STORY_LOG='+logFile+'\n',{flag:'a'})
console.log('Story',n,'publicado',post.id)
