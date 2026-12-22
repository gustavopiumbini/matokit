---
name: modo-campanha
description: Produz uma campanha inteira a partir de um brief tratado como dados validados — matriz de ganchos × formatos × CTAs gerada de uma timeline só, com cache de segmentos, posters/capas e manifesto de entrega. Use quando o usuário pedir "campanha", "várias versões do anúncio", "matriz de criativos", "testar ganchos/CTAs" ou lote de vídeos do mesmo produto.
---

# Modo Campanha

Campanha boa não é renderizar 30 vídeos do zero: é **uma timeline-mãe** com
segmentos reutilizáveis e uma matriz de variações montada por recombinação.
O brief vira dado validado antes de virar vídeo — claim sem fonte não entra.

## 1. Brief como dados (validar antes de produzir)

Crie `brief.json` e valide campo a campo; o que faltar, pergunte uma vez só:

```json
{
  "produto": "nome exato",
  "assets": [{"arquivo": "produto.png", "tipo": "foto", "licenca": "própria"}],
  "fontes": {"titulo": "Archivo Black", "texto": "Inter"},
  "duracoes_s": [6, 15, 30],
  "formatos": ["9:16", "1:1", "16:9"],
  "claims": [{"texto": "frete grátis acima de R$ 199", "fonte": "site, conferido 2026-12-22"}],
  "ctas": ["Comprar agora", "Ver o drop"],
  "plataformas": ["reels", "tiktok", "youtube-shorts"]
}
```

Regras de validação:
- Todo asset existe no disco e tem licença registrada (própria/CC0/autorizada).
- Toda claim tem `fonte` verificável; sem fonte, a claim sai ou vira pergunta.
- Fonte tipográfica existe ou tem substituta livre nomeada.
- Duração × formato × plataforma são combinações que a plataforma aceita.

## 2. Timeline-mãe e cache de segmentos

Quebre o vídeo em segmentos nomeados: `gancho`, `prova`, `produto`, `oferta`, `cta`.
Renderize cada segmento **uma vez** por formato e guarde em `cache/segmentos/`
com hash do conteúdo (texto + asset + estilo). Variação nova só renderiza o
segmento que mudou; o resto é concatenação com ffmpeg (`concat` demuxer,
mesmo codec/fps/resolução em todos).

## 3. Matriz de variações

Gere a matriz ganchos × formatos × CTAs, mas **pode** antes de renderizar:
- Máximo prático: 3 ganchos × 2 formatos × 2 CTAs = 12 peças por rodada.
- Cada peça ganha ID legível: `g2-f916-cta1` (gancho 2, 9:16, CTA 1).
- Aprove frames de 1 peça por gancho antes de gerar a matriz inteira.

## 4. Posters e manifesto

- Poster/capa de cada peça: frame do gancho ou do produto, texto mínimo,
  exportado junto (`.jpg` mesmo nome do vídeo).
- `manifesto.csv`/`manifesto.json`: ID, arquivo, formato, duração, gancho,
  CTA, claims usadas, loudness medido, status de QC. É o que o usuário sobe
  no gerenciador de anúncios sem caçar arquivo.

## 5. QC de lote

- Rode `scripts/qc_video.py` em todas as peças; qualquer uma fora do padrão
  (resolução, fps, loudness, trecho parado) volta para a fila, não para o cliente.
- Confira 1 peça de cada gancho em tamanho de celular antes de entregar o lote.
- Entregue pasta organizada: `videos/`, `posters/`, `manifesto.csv`, `brief.json`.
