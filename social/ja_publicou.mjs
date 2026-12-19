const id='17841471391169991', tz='America/Sao_Paulo'
const day=t=>new Date(t).toLocaleDateString('sv-SE',{timeZone:tz})
const today=day(Date.now())
const r=await fetch('https://graph.facebook.com/v25.0/'+id+'/media?fields=timestamp&limit=10',{signal:AbortSignal.timeout(30000),headers:{Authorization:'Bearer '+process.env.META_TOKEN}})
const obj=await r.json()
if(!r.ok)throw Error('Meta HTTP '+r.status+' código '+Number(obj.error?.code))
const n=(obj.data||[]).filter(p=>day(p.timestamp)===today).length
console.log('Posts no feed hoje:',n)
process.exit(n>0?0:1)
