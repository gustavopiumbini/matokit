---
name: filme-epico
description: Cria filme épico curto (15–60s) com partículas que se juntam e viram texto, objeto, número ou globo, usando Canvas/WebGL renderizado frame a frame em Chrome headless + ffmpeg. Use quando o usuário pedir "filme épico", "partículas virando texto/logo/número", "abertura cinematográfica", "vídeo de partículas", "globo de partículas", "reveal épico", manifesto de marca, lançamento com impacto visual ou qualquer vídeo onde milhares de pontos/luzes formam formas em sequência.
---

# Filme Épico — Partículas que viram forma

Vídeo curto em que milhares de partículas (pontos de luz, poeira dourada, fagulhas) nascem do escuro, se organizam em uma forma reconhecível (palavra, logo, número, objeto, globo), respiram por um instante e se desfazem para formar a próxima. Sem câmera real, sem IA de vídeo: tudo é matemática determinística renderizada frame a frame — o que significa controle total, texto sempre legível e render reproduzível.

## Quando usar / quando não usar

- **Use** para: abertura de marca, manifesto, reveal de logo/nome, contagem ou número de impacto ("10 anos", "1 milhão"), lançamento de produto com silhueta simples, encerramento épico.
- **Não use** para: vídeo com pessoa falando (use reels-motion), produto realista em 3D (use produto-3d), texto longo na tela (partícula só sustenta palavra curta ou número).

## Perguntas mínimas (só o que falta)

Faça no máximo estas 4, e só as que o pedido não respondeu. Se o usuário não souber, proponha o padrão entre parênteses e siga.

1. Quais formas aparecem, em que ordem? (ex.: poeira → "TSEY" → olho/logo → "2026")
2. Formato e duração? (padrão: 9:16, 20s; alternativa 16:9)
3. Paleta: cor das partículas e do fundo? (padrão: dourado quente sobre preto azulado)
4. Áudio: trilha épica, silêncio, ou narração por cima? (padrão: trilha + impacto sonoro em cada forma)

## Regras de ouro

1. **Uma forma por vez, legível por ≥ 1,2s.** Se a forma não lê em screenshot, não lê em vídeo.
2. **Palavra curta vence frase.** Máx. ~10 caracteres por forma de texto; número pode ter até 7 dígitos + símbolo.
3. **Partícula tem dono:** cada partícula tem alvo (ponto da forma atual) e viaja até ele com easing + ruído. Nunca teleporte.
4. **Determinismo:** seed fixa no RNG. Mesmo código + mesma seed = mesmo vídeo. Isso permite corrigir um frame sem refazer o resto.
5. **Storyboard aprovado antes do render final.** Render de 30s a 60fps = 1.800 frames; não descubra erro de leitura no fim.
6. **Contraste primeiro, brilho depois.** Glow sem contraste vira névoa ilegível.

## Workflow

### 1. Roteiro de formas (beat sheet)

Monte uma tabela antes de codar. Cada linha é um "beat":

| # | Tempo | Forma | Entrada | Permanência | Saída |
|---|-------|-------|---------|-------------|-------|
| 1 | 0,0–3,0s | Poeira ambiente (sem forma) | fade-in lento | — | converge |
| 2 | 3,0–6,5s | Palavra "MARCA" | partículas voam e travam | 1,5s legível | explode suave |
| 3 | 6,5–10,0s | Logo/objeto (silhueta) | recompõe | 1,5s | dissolve |
| 4 | 10,0–14,0s | Número "1.000.000" | recompõe de baixo p/ cima | 2,0s | dissolve |
| 5 | 14,0–20,0s | Globo girando → palavra final | órbita | 2,5s | fade p/ preto |

Regra de tempo por beat: **montagem 1,2–1,8s + permanência legível 1,2–2,5s + desmontagem 0,8–1,2s**. Filme de 20s comporta 4–5 formas; 60s comporta até 10.

### 2. Extrair alvos de cada forma

Cada forma vira uma nuvem de pontos-alvo (x, y) — ou (x, y, z) no globo:

- **Texto/número:** desenhe o texto num canvas offscreen com fonte pesada (800+), leia os pixels com alpha > 128 e amostre N pontos. Fonte fina = forma fraca; use caixa-alta e letter-spacing generoso.
- **Logo/objeto:** carregue PNG/SVG, rasterize, amostre os pixels opacos. Silhueta cheia funciona; contorno fino precisa de espessura mínima de ~6px no raster.
- **Globo:** distribua pontos na esfera com Fibonacci sphere; destaque continentes amostrando um mapa-múndi equiretangular (pixel de terra = ponto mais brilhante/maior). Rotação lenta no eixo Y.
- **Objeto desenhado:** formas paramétricas (círculo, olho, coração, seta) via equações — ver `references/receitas-e-checklist.md`.

Quantidade de partículas: **6.000–15.000** para 1080×1920. Abaixo de 4.000 a forma fica rala; acima de 25.000 o Chrome headless engasga sem WebGL.

### 3. Motor de partículas (Canvas 2D ou WebGL)

Escolha pela contagem:

- **≤ 12.000 partículas:** Canvas 2D com `globalCompositeOperation = 'lighter'` (soma de luz) chega.
- **> 12.000 ou glow pesado:** WebGL (Three.js `THREE.Points` com shader próprio, ou WebGL puro). Ponto redondo via `gl_PointSize` + textura radial suave.

Cada partícula guarda: posição atual, alvo atual, velocidade, tamanho, cor, fase de ruído. A cada frame:

```
força = (alvo - posição) * rigidez        // mola
posição += força * dt + ruído(t, fase)    // respiração/orgânico
```

- **Rigidez** controla a "vontade" de chegar: 0,02 = flutua e demora; 0,08 = trava rápido e seco. Épico pede 0,03–0,05 com overshoot leve.
- **Ruído** (seno/cosseno com fases distintas por partícula, amplitude 1–3px) impede a forma de parecer vetor congelado.
- **Troca de forma:** embaralhe a atribuição partícula→alvo (não mapeie em ordem, senão todo mundo cruza pelo mesmo caminho) e, se a nova forma tem menos pontos, partículas excedentes viram poeira ambiente (alvo aleatório, alpha baixo).
- **Profundidade fake:** partículas com z simulado ganham tamanho/alpha proporcionais; no globo, z é real e quem está atrás some (alpha × 0,15).

### 4. Câmera e composição

- Câmera **quase parada**: zoom lento de 1,00 → 1,06 ao longo do filme (push-in) ou leve deriva lateral. Movimento de câmera + movimento de partícula = enjoo.
- Forma ocupa **55–75% da largura** útil; margem de segurança de 8% em cada lado (9:16: respeite a zona de UI do Reels — nada importante nos 250px inferiores nem nos 120px superiores a 1080×1920).
- Fundo: preto nunca puro (#05070d), com vinheta radial sutil e, se quiser, poeira ambiente fora de foco (partículas grandes, alpha 0,03–0,08, derivando).
- Glow: desenhe cada partícula 2× (halo grande alpha baixo + núcleo pequeno alpha alto) ou use bloom via CSS/canvas blur numa camada separada. Nunca blur na forma inteira.

### 5. Storyboard / frames de aprovação (obrigatório)

Antes do render final, gere **1 frame-chave por beat** (o instante de máxima legibilidade) + 1 frame de transição:

```bash
node render.mjs --storyboard --times 2.8,5.2,8.8,12.6,17.5 --out storyboard/
montage storyboard/*.png -tile 5x1 -geometry +8+8 storyboard/contato.png
```

Mostre a folha de contato ao usuário e só avance com aprovação. Critério de aprovação: cada forma lê em 1 segundo, sem explicação. Se não lê no still, ajuste fonte/espessura/contagem — não "resolve no movimento".

### 6. Render frame a frame (Chrome headless)

A página HTML expõe uma função determinística `renderFrame(t)` que desenha o instante `t` (segundos) sem depender de relógio real. O script Node dirige o Chrome via CDP/Puppeteer/Playwright, avança `t` em passos de 1/fps e salva PNG (ou JPEG q92 para acelerar).

```bash
# dependências (uma vez)
npm i puppeteer-core   # usa o Chrome/Chromium já instalado

# render: 1080x1920, 30fps, 20s = 600 frames
node render.mjs --width 1080 --height 1920 --fps 30 --duration 20 --out frames/

# montar vídeo
ffmpeg -framerate 30 -i frames/%05d.png \
  -i trilha.wav -shortest \
  -c:v libx264 -pix_fmt yuv420p -crf 16 -preset slow \
  -c:a aac -b:a 192k -movflags +faststart filme-epico.mp4
```

Detalhes que salvam o render:

- **deviceScaleFactor = 1** e viewport exatamente no tamanho de saída; nada de redimensionar depois.
- Desative animações CSS e `requestAnimationFrame` livre: quem manda no tempo é o script (`t = frame / fps`).
- Aguarde fontes carregarem (`document.fonts.ready`) antes do primeiro frame — fonte trocando no meio destrói a amostragem do texto.
- Renderize em **JPEG q90–92** se o disco/tempo apertar; PNG só se for compor depois.
- Paralelize por trechos se forem > 1.500 frames: 3 processos, cada um um terço dos frames, mesma seed.

### 7. Áudio

- **Trilha:** orquestral/cinematográfica com build; o clímax deve cair no beat da forma mais importante (geralmente a última). Ajuste cortando/esticando a intro, não o clímax.
- **Impactos (whoosh/boom suave):** um por troca de forma, no instante em que a forma trava (não quando começa a montar). Volume 6–10 dB abaixo da trilha.
- **Silêncio antes do reveal final:** 0,3–0,5s de respiro antes da última forma aumenta o impacto mais que qualquer boom.
- Loudness final: **−14 LUFS integrados, true peak ≤ −1 dBTP** (padrão de redes sociais).

```bash
ffmpeg -i filme.mp4 -af loudnorm=I=-14:TP=-1:LRA=11 -c:v copy filme-final.mp4
```

### 8. QC com números

Confira antes de entregar (checklist completo em `references/`):

- [ ] Cada forma legível por ≥ 1,2s (meça no vídeo, não no roteiro)
- [ ] Screenshot de cada beat lê sem contexto
- [ ] Sem frame duplicado/perdido: `ffprobe -count_frames` bate com duração × fps
- [ ] Preto do fundo entre #03040a e #0a0d16 (não estourou, não cinza)
- [ ] Loudness −14 ±1 LUFS, pico ≤ −1 dBTP
- [ ] Arquivo ≤ 50 MB para 20s em 1080×1920 (CRF 16–18); se passar, CRF 20
- [ ] Assistiu em tela de celular com brilho médio — partícula fina some em tela barata

## Specs de saída

| Destino | Resolução | FPS | Duração típica | Codec |
|---------|-----------|-----|----------------|-------|
| Reels/TikTok/Shorts | 1080×1920 (9:16) | 30 | 15–30s | H.264, CRF 16–18, yuv420p |
| YouTube/apresentação | 1920×1080 (16:9) | 30 | 20–60s | H.264, CRF 16–18 |
| Feed quadrado | 1080×1080 (1:1) | 30 | 10–20s | H.264, CRF 18 |
| Master p/ edição | 2160×3840 ou 3840×2160 | 30 | — | ProRes 422 / CRF 12 |

60fps só se o movimento for o protagonista (globo girando rápido, explosões); dobra o tempo de render e as redes comprimem igual.

## Armadilhas

- **Texto ilegível:** fonte fina, palavra longa demais ou partícula de menos. Correção: caixa-alta, peso 800+, ≤ 10 caracteres, ≥ 8.000 partículas na forma.
- **Forma "gelatina":** rigidez baixa demais + ruído alto = nunca trava. A permanência precisa de um instante de quase-quietude.
- **Todo mundo pelo mesmo caminho:** atribuição de alvos em ordem cria feixes. Embaralhe sempre.
- **Glow virando névoa:** halo grande demais apaga o desenho. Halo ≤ 3× o núcleo, alpha ≤ 0,25.
- **Render não-determinístico:** `Math.random()` sem seed, `Date.now()`, física dependente de fps. Tudo função de `t` e da seed.
- **Fonte não carregada na amostragem:** alvos extraídos da fonte fallback = forma errada o filme inteiro. Aguarde `document.fonts.ready` e confira o storyboard.
- **Beat apertado:** 6 formas em 12s = ninguém lê nada. Corte formas, não tempos de leitura.
- **Áudio dessincronizado do impacto visual:** o boom vai no travamento da forma; marque esse instante no beat sheet e confira com fone.

## Arquivos desta skill

- `references/receitas-e-checklist.md` — receitas de formas (texto, logo, número, globo, objeto paramétrico), parâmetros de física por clima, código-base do motor e do render, checklist de QC completo.
