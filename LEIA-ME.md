# Página A Chave da Comunicação

## Arquivos
- `index.html`: página de **tráfego** (fechada). Só a VSL aparece; o resto abre no pitch.
- `aberta.html`: página **aberta** (tudo visível desde o início), para bio, orgânico e, depois, remarketing.
- `assets/`: imagens já comprimidas.

## Antes de publicar
1. **Embed:** o `index.html` já está com o embed do teste A/B. Em `aberta.html`, troque o bloco `<div class="video-placeholder">` pelo embed de uma VSL **separada** na VTurb, fora do teste A/B, para não misturar esse público com o tráfego pago.
2. **Abertura no pitch:** já está configurada no próprio `index.html`, sem precisar mexer na VTurb. Quando o player carrega, ele assume o ID do vídeo sorteado, e a página abre no pitch daquela lead:

   | Vídeo | Pitch |
   |---|---|
   | LEAD1 | 975 s (16:15) |
   | LEAD2 | 900 s (15:00) |
   | LEAD3 | 900 s (15:00) |
   | LEAD4 | 920 s (15:20) |

   Os tempos vêm do botão "GARANTA SUA VAGA AGORA!" de cada vídeo. Se trocar vídeos ou tempos, ajuste a tabela `PITCH_POR_VIDEO` no fim do `index.html`.
3. **Pixel:** cole o Pixel da Meta (e UTMify ou GTM, se usar) no bloco "PIXEL / RASTREAMENTO" das duas páginas.
4. **Checkout:** os botões levam para `payfast.greenn.com.br/185305/offer/9IaGha`, o mesmo link do botão da VTurb, e repassam as UTMs da URL.

## Conferir
- **Teste do pitch:** depois de publicar, abra `teste-pitch.html`. É uma cópia da página que abre 8 segundos depois de o vídeo começar a tocar. Se a página abrir, está funcionando. Depois **apague o `teste-pitch.html` do repositório**.
- Abra `index.html?abrir=1` para ver a página inteira sem esperar o vídeo.
- Sem o `?abrir=1`, a página deve mostrar só o vídeo até o minuto do pitch de cada lead.

## Publicar no GitHub Pages
1. Crie um repositório e suba **o conteúdo desta pasta**.
2. Em Settings → Pages, escolha a branch `main` e a pasta `/ (root)`.
3. Se for usar o domínio próprio, configure o domínio em Settings → Pages (Custom domain) e o CNAME no seu DNS.
