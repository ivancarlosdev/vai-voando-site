# Site Vai Voando - Morada do Sol Viagens

Site estático (GitHub Pages, pasta `/docs`) com pacotes atualizados todo dia.

## Onde mudar os dados da agência
Tudo em `docs/config.js`: WhatsApps, e-mail, Instagram, endereço, serviços.
Textos das páginas: `docs/quem-somos.html` e `docs/formas-de-pagamento.html`.
Logo e ícones: `docs/marca/`.

## Atualização diária dos pacotes
`.github/workflows/atualizar.yml` roda todo dia às 06:17 (Brasília), executa
`scripts/atualizar.mjs`, que lê o portal da Cativa (viajandocomdesconto.com),
reduz as fotos para WebP e grava `docs/ofertas.json` + `docs/img/`.
Se vier dado suspeito (poucos pacotes), a atualização é abortada e o site mantém o anterior.
Para rodar na hora: aba **Actions > Atualizar ofertas > Run workflow**.

## Publicação
GitHub > Settings > Pages > Branch `main`, pasta `/docs`.
Domínio principal: **www.vaivoandomoradadosol.com.br**

### DNS na GoDaddy (vaivoandomoradadosol.com.br)
- 4 registros **A** com nome `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153, 185.199.111.153
- 1 registro **CNAME** nome `www` apontando para `ivancarlosdev.github.io`
- No GitHub (Pages > Custom domain): `www.vaivoandomoradadosol.com.br` e marcar **Enforce HTTPS**.

### vaivoandomoradadosol.com
O GitHub aceita um só domínio por site. Na GoDaddy use **Encaminhamento de domínio**
do `.com` para `https://www.vaivoandomoradadosol.com.br` (permanente, 301).

## Instagram diário
`.github/workflows/instagram-diario.yml` roda todo dia às 9h (Brasília) e alterna:
- **Dia de ofertas** (19/12/2026 e a cada 2 dias): carrossel com 5 pacotes (3 nacionais + 2 internacionais),
  um flyer por slide com preço do catálogo. Nenhum pacote se repete em 30 dias e o mesmo destino só volta
  após 7 dias (3 dias se faltar opção). Se não houver 5 válidos, publica o carrossel de dicas.
- **Dia de dicas**: carrossel com 3 atrações de um destino de `social/destinos.json`.
Prévia sem publicar: Actions > Instagram diário via Meta > Run workflow (campo `modo`: ofertas ou dicas).
Fontes Montserrat em `social/fonts/` (licença OFL).

### Horários e confiabilidade
- O agendamento do GitHub atrasa ou falha. Por isso o **Relógio do Instagram** (`relogio.yml`) espera até as 9h,
  dispara o post diário e se reagenda sozinho. Se ele parar, rode-o uma vez em Actions > Relógio do Instagram > Run workflow.
- Os horários agendados em `instagram-diario.yml` ficam como reserva; o fluxo não publica duas vezes no mesmo dia.
- Os Stories começam quando o post do dia é publicado e seguem a cada 2h30 até as 23h (máximo 5).
