# Filme Épico — Receitas e Checklist

Receitas práticas para cada tipo de forma, parâmetros de física por clima, código-base e QC detalhado. Complementa o `SKILL.md`.

## 1. Receitas de extração de alvos

### 1.1 Texto e número

```js
function alvosDeTexto(texto, { largura, altura, fonte, qtd }) {
  const c = document.createElement('canvas');
  c.width = largura; c.height = altura;
  const ctx = c.getContext('2d');
  ctx.font = fonte;                       // ex.: '800 220px Inter, sans-serif'
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#fff';
  ctx.fillText(texto, largura / 2, altura / 2);
  const img = ctx.getImageData(0, 0, largura, altura).data;
  const candidatos = [];
  for (let y = 0; y < altura; y += 2)
    for (let x = 0; x < largura; x += 2)
      if (img[(y * largura + x) * 4 + 3] > 128) candidatos.push([x, y]);
  return amostrar(candidatos, qtd);       // embaralha e pega qtd, com jitter ±1px
}
```

- Ajuste o tamanho da fonte para o texto ocupar 55–75% da largura: meça com `ctx.measureText` e escale.
- Número com separador ("1.000.000") lê melhor que dígitos corridos; símbolo ("%", "×", "anos") pode entrar menor, como segunda linha.
- Duas linhas: amostre cada linha separadamente e some os alvos; linha de apoio com 40% das partículas e tamanho menor.
- Acento e cedilha: confira no storyboard — til e cedilha são os primeiros a sumir com partícula de menos.

### 1.2 Logo / silhueta (PNG ou SVG)

- Rasterize em 2× a resolução final e amostre; silhueta cheia > contorno.
- Se o logo é só contorno fino, dilate a máscara (desenhe a imagem deslocada 1–2px em 8 direções) antes de amostrar, ou a forma fica esquelética.
- Logo com detalhe interno (olho, letra vazada): o vazio precisa de ≥ 24px no raster final para continuar vazio na forma.
- Fundo transparente obrigatório; PNG com fundo branco vira retângulo de partículas.

### 1.3 Globo

```js
function alvosGlobo(qtd, raio, mapaTerra /* ImageData equiretangular ou null */) {
  const pontos = [];
  const dourado = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < qtd; i++) {
    const y = 1 - (i / (qtd - 1)) * 2;
    const r = Math.sqrt(1 - y * y);
    const theta = dourado * i;
    const x = Math.cos(theta) * r, z = Math.sin(theta) * r;
    // terra ou oceano? converte p/ lat/lon e consulta o mapa
    const lon = Math.atan2(z, x), lat = Math.asin(y);
    const terra = mapaTerra ? consultarMapa(mapaTerra, lat, lon) : false;
    pontos.push({ x: x * raio, y: y * raio, z: z * raio, terra });
  }
  return pontos;
}
```

- Terra: partícula maior (1,6×) e mais brilhante; oceano: menor e alpha 0,25. Sem essa diferença, vira bola de pontos genérica.
- Rotação: 6–10°/s no eixo Y, com leve inclinação axial (23,5° vende "planeta" na hora). Projeção ortográfica simples basta; perspectiva leve (f = 900) dá volume.
- Quem está atrás (z < 0): alpha × 0,12, tamanho × 0,7 — some sem desaparecer, mantém a esfera legível.
- Arcos de conexão entre cidades: curva de Bézier quadrática com ponto de controle elevado; 1–3 arcos, pulsando. Mais que isso vira teia.
- Transição globo → palavra: as partículas da frente voam para os alvos do texto; as de trás viram poeira. Funciona sempre.

### 1.4 Objetos paramétricos (sem imagem)

Formas desenhadas por equação, úteis quando não há logo:

- **Círculo/anel:** pontos em ângulos uniformes, raio com jitter ±2px.
- **Olho:** duas curvas quadráticas espelhadas + íris circular; pupila vazia (sem partículas no centro).
- **Coração:** curva paramétrica clássica `x=16sen³t`, `y=13cos t−5cos 2t−2cos 3t−cos 4t`, preenchida por amostragem interna.
- **Seta/chevron:** polígono amostrado por rejeição (ponto dentro do polígono?).
- **Onda/linha de horizonte:** `y = A·sen(kx + φ)` com várias fileiras defasadas — ótima forma de respiro entre textos.
- **Estrela/sol com raios:** raio modulado por `|cos(n·θ/2)|`.

Preenchimento por rejeição: sorteie pontos na caixa delimitadora e aceite os que caírem dentro da forma (teste matemático ou máscara rasterizada).

## 2. Física por clima

| Clima | Rigidez | Ruído (px) | Montagem | Cor/tamanho | Uso |
|-------|---------|-----------|----------|-------------|-----|
| Épico solene | 0,035 | 1,5 | 1,6s | dourado, 2–3px | manifesto, marca premium |
| Energia/tech | 0,07 | 2,5 | 1,0s | ciano/branco, 1,5–2,5px | lançamento, app, dados |
| Sonho/poético | 0,025 | 3,5 | 2,2s | pastel, 2–4px, alpha baixo | institucional emotivo |
| Impacto seco | 0,10 | 0,8 | 0,7s | branco quente, 2px | número de choque, contagem |

- **Overshoot:** velocidade com inércia (mola + amortecimento 0,86–0,92) faz a partícula passar do alvo e voltar — é o que separa "épico" de "slideshow". Sem inércia (lerp puro), o movimento morre antes de chegar.
- **Stagger:** cada partícula tem atraso de partida aleatório de 0–0,35s; sem isso, a forma monta como bloco único.
- **Explosão de saída:** impulso radial a partir do centro da forma (força 2–6 px/frame, decaindo) por 0,25s antes de voar para a próxima forma. Dá o "sopro" entre beats.
- **Respiração na permanência:** escala da forma oscilando 1,000–1,008 em ciclo de 2,4s + ruído individual. Parado absoluto = imagem congelada.

## 3. Código-base do motor (Canvas 2D)

```js
// RNG com seed (mulberry32) — determinismo total
function rng(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

class Particula {
  constructor(rand, W, H) {
    this.x = rand() * W; this.y = rand() * H;
    this.vx = 0; this.vy = 0;
    this.tx = this.x; this.ty = this.y;         // alvo
    this.atraso = rand() * 0.35;
    this.fase = rand() * Math.PI * 2;
    this.tam = 1.4 + rand() * 1.8;
    this.alpha = 0.55 + rand() * 0.45;
  }
  passo(t, dt, rigidez, ruido) {
    if (t < this.atraso) return;
    const ax = (this.tx - this.x) * rigidez;
    const ay = (this.ty - this.y) * rigidez;
    this.vx = (this.vx + ax) * 0.88;           // inércia + amortecimento
    this.vy = (this.vy + ay) * 0.88;
    this.x += this.vx + Math.sin(t * 1.7 + this.fase) * ruido * dt * 60;
    this.y += this.vy + Math.cos(t * 1.3 + this.fase * 1.7) * ruido * dt * 60;
  }
}
```

Troca de forma: embaralhe os alvos (Fisher–Yates com o RNG da seed), atribua 1 a 1; sobra de partículas → alvo de poeira (posição aleatória, alpha alvo 0,15); falta → partículas extras nascem da poeira.

**Importante p/ determinismo no render:** simule sempre do t=0 até o t pedido em passos fixos de 1/120s, ou avance o estado frame a frame em ordem. Nunca pule direto para um t arbitrário com física acumulativa — o storyboard e o render final precisam coincidir. Para storyboard rápido, simule em ordem crescente de tempos.

## 4. Render com Chrome headless (esqueleto)

```js
// render.mjs — node render.mjs --fps 30 --duration 20 --out frames/
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const args = Object.fromEntries(process.argv.slice(2).map((a, i, arr) =>
  a.startsWith('--') ? [a.slice(2), arr[i + 1]] : []).filter(Boolean));
const W = +args.width || 1080, H = +args.height || 1920;
const FPS = +args.fps || 30, DUR = +args.duration || 20;
fs.mkdirSync(args.out || 'frames', { recursive: true });

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME || '/usr/bin/chromium',
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--force-color-profile=srgb'],
});
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
await page.goto('file://' + process.cwd() + '/filme.html');
await page.evaluate(() => document.fonts.ready);

const total = Math.round(FPS * DUR);
for (let f = 0; f < total; f++) {
  await page.evaluate((t) => window.renderFrame(t), f / FPS);
  await page.screenshot({
    path: `${args.out}/${String(f).padStart(5, '0')}.png`,
  });
  if (f % 60 === 0) console.log(`${f}/${total}`);
}
await browser.close();
```

- `window.renderFrame(t)` desenha o instante t de forma síncrona (sem rAF).
- WebGL: adicione `--use-gl=angle` se o headless recusar contexto; confira um frame de teste antes do render inteiro.
- Velocidade típica: 8–25 frames/s em Canvas 2D 1080×1920 com 10k partículas. 600 frames ≈ 0,5–1,5 min. Se passar de 5 min, reduza partículas ou vá de WebGL.

## 5. Paletas testadas

| Nome | Fundo | Partícula | Acento | Clima |
|------|-------|-----------|--------|-------|
| Ouro noturno | #05070d | #f5c86b → #fff3d6 | #b8860b | premium, manifesto |
| Gelo tech | #04060e | #7dd7ff → #ffffff | #2563eb | dados, app, IA |
| Brasa | #0d0505 | #ff9a3c → #ffe8c9 | #dc2626 | esporte, urgência |
| Verde vivo | #04100a | #6ee7a0 → #eafff1 | #059669 | natureza, finanças |
| Mono prata | #070708 | #d4d4d8 → #ffffff | #71717a | minimalista, moda |

Gradiente por partícula: interpole a cor pela distância ao centro da forma ou por um valor aleatório fixo por partícula (nunca por frame — cintila).

## 6. Checklist de QC completo

**Legibilidade**
- [ ] Screenshot de cada beat lê em ≤ 1s, sem legenda
- [ ] Permanência legível ≥ 1,2s por forma (cronometrado no vídeo)
- [ ] Acentos/cedilha visíveis nas palavras
- [ ] Margens: forma dentro de 8% das bordas; zona de UI do Reels livre

**Movimento**
- [ ] Nenhuma forma "congela" (respiração visível, sem tremedeira)
- [ ] Transições sem feixes direcionais óbvios
- [ ] Câmera: push-in imperceptível como movimento, perceptível como intenção
- [ ] Sem cintilação de cor/tamanho entre frames vizinhos

**Técnico**
- [ ] Frames = duração × fps (`ffprobe -count_frames -select_streams v:0`)
- [ ] Resolução e fps conforme spec; `pix_fmt=yuv420p`
- [ ] Loudness −14 ±1 LUFS, true peak ≤ −1 dBTP
- [ ] Impactos sonoros no travamento de cada forma (±2 frames)
- [ ] Tamanho de arquivo dentro do limite da plataforma
- [ ] Teste em celular com brilho 50% e em tela pequena (miniatura lê?)

**Entrega**
- [ ] MP4 final + storyboard aprovado arquivado junto
- [ ] Seed e parâmetros anotados (para reproduzir/ajustar depois)
- [ ] Versão sem áudio, se o cliente for narrar por cima
