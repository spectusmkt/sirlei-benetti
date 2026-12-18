# Páginas da Sirlei Benetti

## Endereços
| Caminho | Página | Uso |
|---|---|---|
| `/acc/` | **Fechada** (abre no pitch) | Tráfego pago |
| `/cc/` | **Aberta** (tudo visível) | Bio e orgânico |
| `/` | Redireciona para `/cc/` | |

Domínio: `sirleibenetticursos.com.br` (DNS no Registro.br apontando para o GitHub Pages).

## O que já está configurado
- **Embeds:** `/acc` e `/cc` usam o player da VSL cortada da Lead 3 (vid-6b24c1cd…, 14:29). O teste A/B antigo (ab-6b0e15a4…) saiu da página.
- **Abertura no pitch (`/acc`):** feita pela própria página, que lê o ID do vídeo. Tabela `PITCH_POR_VIDEO` no fim de `acc/index.html`:
  - LEAD3 CORTADA v1: 663 s (11:03), player atual
  - Vídeos antigos (mantidos na tabela caso voltem a um teste A/B):
    - LEAD1: 975 s (16:15)
    - LEAD2: 900 s (15:00)
    - LEAD3: 900 s (15:00)
    - LEAD4: 920 s (15:20)
- **Pixel da Meta (1060841889379740):** PageView e InitiateCheckout (clique no botão).
- **Checkout:** `payfast.greenn.com.br/185305/offer/9IaGha`, repassando as UTMs da URL.

## Conferir
- `/acc/?abrir=1` mostra a página inteira sem esperar o vídeo.
