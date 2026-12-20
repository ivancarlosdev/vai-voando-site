import fs from 'node:fs'
// Calcula quanto esperar até o próximo disparo do post diário (9h de Brasília).
const tz='America/Sao_Paulo', ALVO=9, MAX=345*60
const parts=Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:tz,hourCycle:'h23',hour:'2-digit',minute:'2-digit',second:'2-digit'}).formatToParts(new Date()).map(p=>[p.type,p.value]))
const agora=Number(parts.hour)*3600+Number(parts.minute)*60+Number(parts.second)
let falta=ALVO*3600-agora
const disparar=falta<=0&&falta>-3600
if(falta<=-3600)falta+=86400
const espera=disparar?0:Math.min(MAX,falta)
fs.writeFileSync(process.env.GITHUB_ENV||'/dev/null',`DISPARAR=${disparar?'sim':'não'}\nESPERA=${espera}\n`,{flag:'a'})
console.log(disparar?'Hora do post diário':`Próxima verificação em ${Math.round(espera/60)} min`)
