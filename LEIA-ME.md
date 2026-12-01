# Páginas da Sirlei Benetti

## Endereços
| Caminho | Página | Uso |
|---|---|---|
| `/acc/` | **Fechada** (abre no pitch de cada lead) | Tráfego pago, com o teste A/B das 4 leads |
| `/cc/` | **Aberta** (tudo visível) | Bio e orgânico |
| `/` | Redireciona para `/cc/` | |

Domínio: `sirleibenetticursos.com.br` (DNS no Registro.br apontando para o GitHub Pages).

## O que já está configurado
- **Embeds:** `/acc` usa o teste A/B (ab-6b0e15a4…); `/cc` usa o player avulso (6b0e339e…).
- **Abertura no pitch (`/acc`):** feita pela própria página, que lê o vídeo sorteado. Tabela `PITCH_POR_VIDEO` no fim de `acc/index.html`:
  - LEAD1: 975 s (16:15)
  - LEAD2: 900 s (15:00)
  - LEAD3: 900 s (15:00)
  - LEAD4: 920 s (15:20)
- **Pixel da Meta (1060841889379740):** PageView e InitiateCheckout (clique no botão).
- **Checkout:** `payfast.greenn.com.br/185305/offer/9IaGha`, repassando as UTMs da URL.

## Conferir
- `/acc/?abrir=1` mostra a página inteira sem esperar o vídeo.
