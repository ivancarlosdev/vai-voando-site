import fs from 'node:fs'
const tz='America/Sao_Paulo'
const day=t=>new Date(t).toLocaleDateString('sv-SE',{timeZone:tz})
const today=day(Date.now())
const out=v=>{fs.writeFileSync(process.env.GITHUB_ENV||'/dev/null','ESPERA='+v+'\n',{flag:'a'});console.log('ESPERA='+v);process.exit(0)}
const file='instagram/'+today+'/post.json'
if(!fs.existsSync(file))out('fim')
const total=Number(JSON.parse(fs.readFileSync(file,'utf8')).stories)||0
const logFile='stories-log/'+today+'.json'
const log=fs.existsSync(logFile)?JSON.parse(fs.readFileSync(logFile,'utf8')):[]
if(log.length>=total)out('fim')
const last=Math.max(0,...log.map(x=>Date.parse(x.at)))
const hora=t=>Number(new Date(t).toLocaleString('en-US',{timeZone:tz,hour:'numeric',hourCycle:'h23'}))
if(hora(Date.now())>=23)out('fim')
const next=Math.max(Date.now(),last?last+150*60000:0)
const h=Number(new Date(next).toLocaleString('en-US',{timeZone:tz,hour:'numeric',hourCycle:'h23'}))
if(day(next)!==today||h>=23)out('fim')
out(Math.max(60,Math.ceil((next-Date.now())/1000)+60))
