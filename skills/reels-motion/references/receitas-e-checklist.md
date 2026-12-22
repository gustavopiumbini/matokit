# Reels Motion — Receitas e Checklist

Biblioteca de metáforas visuais, implementação das passagens/entradas, esqueleto de timeline e QC detalhado. Complementa o `SKILL.md`.

## 1. Biblioteca de objetos (substantivo → desenho)

Desenhe cada objeto como path SVG simples (viewBox 0 0 200 200, traço 8, cantos redondos) ou forma de Canvas equivalente. Silhueta primeiro.

### Concretos (desenho direto)
café→xícara com vapor · dinheiro→nota/moeda com $ · celular→retângulo com tela · carro→silhueta lateral · casa→telhado+porta · livro→livro aberto · relógio→círculo com ponteiros · foguete→foguete com chama · gráfico→barras subindo · coração→coração · lâmpada→lâmpada com raios · chave→chave · cadeado→cadeado · avião→avião de papel ou jato · globo→círculo com meridianos · câmera→câmera · fone→headphone · tênis→silhueta de tênis · camiseta→camiseta · caixa→caixa isométrica · sacola→sacola de compra · troféu→taça · alvo→círculos concêntricos + flecha · escudo→escudo · engrenagem→engrenagem · bateria→bateria com nível · nuvem→nuvem · sol/lua→círculo com raios/crescente · árvore→árvore · ponte→arco com pilares · escada→degraus · porta→porta entreaberta · espelho→moldura oval · balança→balança de pratos · imã→ímã em U · quebra-cabeça→peça de puzzle · dado→cubo com pontos · mapa→mapa dobrado com pino · sino→sino · fogueira→chama · gota→gota · folha→folha · estrela→estrela · coroa→coroa · martelo→martelo · tesoura→tesoura · pincel→pincel · microfone→mic · alto-falante→speaker com ondas · olho→olho · mão→mão (simplificada) · cérebro→cérebro (contorno ondulado) · músculo→braço flexionado.

### Abstratos (metáfora combinada)
tempo→relógio/ampulheta · sucesso→troféu/seta subindo · fracasso→gráfico caindo/ovo quebrado · ideia→lâmpada · problema→nó/engrenagem travada · solução→chave/peça de puzzle encaixando · crescimento→planta/gráfico · queda→seta descendo · velocidade→raio/linhas de movimento · segurança→escudo/cadeado · liberdade→pássaro/gaiola aberta · conexão→nós ligados · rede→teia de pontos · energia→raio/bateria · foco→alvo/lupa · dinheiro parado→cofrinho · dívida→bola de ferro com corrente · hábito→loop circular · rotina→engrenagem girando · medo→sombra grande · coragem→leão simplificado/chama · marca→etiqueta/logo · público→multidão de cabeças · venda→etiqueta de preço · desconto→% grande · urgência→relógio com alarme · qualidade→selo/medalha · processo→esteira/etapas numeradas · começo→botão play/broto · fim→bandeira quadriculada · segredo→cadeado/cofre · verdade→lupa · mentira→máscara · futuro→telescópio/horizonte · passado→foto antiga/relógio voltando.

Regra: se a metáfora precisa de explicação, troque. O objeto tem 0,5s para ser entendido.

## 2. Implementação das passagens

Todas são função de `p` = progresso 0→1 da passagem (já com easing aplicado). Easings úteis:

```js
const easeInOut = p => p < .5 ? 4*p*p*p : 1 - Math.pow(-2*p + 2, 3) / 2;
const easeOutBack = p => { const c = 1.70158; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };
const easeOutBounce = p => { /* bounce clássico p/ letras que caem */ };
```

### 2.1 Morph de contorno (nº 1)
Reamostre os dois paths para N=120 pontos igualmente espaçados (via `getPointAtLength` em SVG, ou amostragem própria em Canvas). Alinhe o ponto inicial dos dois (o ponto mais alto de cada forma) para não torcer. Interpole ponto a ponto com `easeInOut`. Formas com "buracos" (rosquinha, letra O): morph só do contorno externo + buraco aparece com fade/escala.

### 2.2 Redesenho (nº 2)
`stroke-dasharray = comprimento; stroke-dashoffset` anima: forma A se apaga do fim para o começo (0–45%), pausa de 5%, forma B se desenha (50–100%). Traço com `linecap=round`. Funciona só com objetos de linha (sem preenchimento) — ou preenchimento entra com fade no fim.

### 2.3 Giro de moeda / flip (nº 3 e 4)
`scaleX = cos(p * π)`; quando `p` cruza 0,5, troca o desenho. Adicione sombra elíptica que encolhe junto e leve brilho no "perfil". É a passagem coringa: esconde qualquer incompatibilidade de forma.

### 2.4 Squash & stretch (nº 5)
`scaleY = 1 − 0,45·sen(p·π)`, `scaleX = 1 + 0,3·sen(p·π)`; troca a forma no pico do amassado (p=0,5). Base do objeto fixa no "chão" (transform-origin embaixo) para não flutuar.

### 2.5 Explosão em peças / desmonte (nº 6 e 7)
Objeto montado a partir de 5–9 sub-paths nomeados. Explosão: cada peça voa para fora (direção do centro + rotação) até p=0,5 e as peças da nova forma voam de volta. Desmonte: peças saem em ordem com stagger de 60ms, deslizando pelo eixo natural (tampa sobe, base desce). Guarde a lista de peças por objeto no storyboard — objeto de path único não desmonta.

### 2.6 Derretimento (nº 8)
Desloque cada ponto do contorno para baixo com amplitude ∝ ruído(x) · sen(p·π); no meio, a forma é uma "poça" achatada; depois sobe como nova forma. Canvas facilita (desenho por fatias horizontais com offset).

### 2.7 Inflar (nº 9) e carimbo (nº 18)
Inflar: escala `1 + 0,5·sen(p·π)` com troca no pico + leve tremida. Carimbo: objeto cai de −40px com aceleração, squash no impacto, anel de poeira (círculo expandindo com fade) e a nova forma "levantando" do impacto.

### 2.8 Zoom através / zoom out (nº 10 e 11)
Escala do objeto 1→6 com fade do detalhe virando fundo; a nova forma nasce pequena no centro do detalhe e cresce até o tamanho normal. Exige detalhe com "furo" ou superfície que possa virar cenário (tela, olho, porta, lente).

### 2.9 Traço-corda (nº 12), partículas (nº 13), glitch (nº 14)
Corda: o contorno vira linha aberta que se desenrola e se enrola na nova forma (interpolação de pontos com "onda" viajante). Partículas: amostre 800–2.000 pontos da forma, voo com stagger curto (0,4s) — versão mini da filme-epico. Glitch: fatias horizontais deslocadas aleatoriamente (seed fixa) + canais RGB separados por 2–4 frames no meio da troca.

### 2.10 Origami (nº 15), líquido (nº 16), sombra (nº 17), espiral (nº 19), crescimento (nº 20)
Origami: objeto como malha de triângulos que dobram em torno das arestas (scaleX por triângulo). Líquido: máscara da nova forma revelada por nível que sobe com onda senoidal na superfície. Sombra: objeto achata para a elipse da sombra (scaleY→0,08, cor escura), a sombra assume a silhueta nova e o objeto "desachata". Espiral: rotação 0→540° com escala 1→0,1→1, troca no centro. Crescimento: escala a partir da base com ramificações desenhando (draw-on) até a forma; ideal para planta/gráfico/árvore.

## 3. Implementação das entradas de texto

1. **Carimbo:** escala 1,6→1 em 0,18s com `easeOutBack` invertido (impacto), rotação −3°, anel de poeira opcional.
2. **Contador:** valor = alvo × easeOut(p), formatado com separador de milhar; dura 0,6–1,0s e trava com pop de 1,06.
3. **Máquina de escrever:** revela 1 caractere a cada 35–50ms + cursor piscando 2× no fim.
4. **Deslize com máscara:** container com `overflow:hidden`; texto translateY 110%→0 em 0,45s easeOut.
5. **Pop elástico:** cada letra escala 0→1 com `easeOutBack`, stagger 30ms.
6. **Sublinhado desenhado:** palavra fade rápido; traço SVG draw-on em 0,4s, levemente irregular (path com 3 pontos e jitter).
7. **Faixa/etiqueta:** retângulo escalaX 0→1 (origem à esquerda) em 0,35s; texto fade+deslize 80ms depois.
8. **Letras que caem:** cada letra translateY −60px→0 com `easeOutBounce`, stagger 45ms.

Saída do texto: fade + deslize curto (0,25s) sincronizado com o início da próxima transformação — texto não some sozinho no meio do nada.

## 4. Esqueleto de timeline (HTML/JS)

```html
<canvas id="c" width="1080" height="1920"></canvas>
<script>
// ===== dados do vídeo (gerados a partir do mapa de transformações) =====
const BEATS = [
  // t: instante em que a forma TRAVA (substantivo falado)
  { t: 0.6, forma: 'xicara', passagem: 'queda', texto: null },
  { t: 2.1, forma: 'proibido', passagem: 'redesenho', texto: { tipo: 'carimbo', valor: 'PROIBIDO' } },
  { t: 4.3, forma: 'globo', passagem: 'morph', texto: { tipo: 'contador', valor: 12, sufixo: ' países' } },
  // ...
];
const DUR_PASSAGEM = 0.6;   // começa 0,45s antes do beat, trava nele
const LEGENDA = [           // do Whisper/TTS: palavra, início, fim
  { p: 'Isso', i: 0.00, f: 0.28 }, { p: 'aqui', i: 0.28, f: 0.55 }, /* ... */
];

window.renderFrame = function (t) {
  const ctx = document.getElementById('c').getContext('2d');
  desenharFundo(ctx, t);
  // acha o beat atual e o próximo; se t está numa passagem, interpola
  const { atual, proximo, p } = estadoEm(t, BEATS, DUR_PASSAGEM);
  desenharObjeto(ctx, atual, proximo, p, t);   // inclui respiração/idle
  desenharTextoTela(ctx, atual, t);
  desenharLegenda(ctx, LEGENDA, t);
};
</script>
```

Idle do objeto entre transformações (nunca morto): flutuação senoidal de ±6px em 2,4s, sombra acompanhando, vapor/brilho/pulso conforme o objeto. Gesto extra se o intervalo passar de 3s (giro curto, piscada, quique).

## 5. Voz: roteiro → timestamps

```bash
# TTS por frase (exemplo com edge-tts; qualquer TTS pt-BR serve)
edge-tts --voice pt-BR-FranciscaNeural --rate=+4% \
  --text "Isso aqui já foi proibido em doze países." --write-media frase01.mp3

# timestamps por palavra de áudio gravado ou TTS
whisper voz.wav --model small --language pt --word_timestamps True \
  --output_format json --output_dir transcricao/
```

- Confira a transcrição contra o roteiro: TTS que lê "12" como "doze" está certo para o ouvido; a legenda mostra "12" se for o combinado — ajuste o texto da legenda manualmente nesses casos.
- Pausas entre frases: 120–250ms. Pausa antes do CTA: 300–400ms (respiro que vende).
- Normalize a voz sozinha para −16 LUFS antes de mixar com a trilha a −16 dB relativos.

## 6. Legenda — parâmetros

| Item | Valor |
|------|-------|
| Bloco | 2–4 palavras, quebra por frase/respiro |
| Fonte | peso 800, 54–68px a 1080 de largura |
| Destaque | palavra atual na cor de destaque + escala 1,06 |
| Contorno | sombra dura 4px ou stroke 8px na cor do fundo |
| Posição | baseline y 1350–1480 (1080×1920), centralizada, margem direita 140px |
| Troca de bloco | corte seco na primeira palavra do bloco (sem fade) |

## 7. Checklist de QC completo

**Roteiro/sincronia**
- [ ] Gancho com movimento nos primeiros 0,5s; promessa nos 3s
- [ ] Transformação trava ±100ms do substantivo (conferir 3 pontos com fone)
- [ ] Nenhum intervalo > 4s sem transformação/gesto
- [ ] CTA único nos últimos 3s; sem cauda morta > 0,5s

**Visual**
- [ ] Objeto legível em 270×480 em todos os beats
- [ ] Passagem nunca repetida 2× seguidas; morph sem torção
- [ ] Texto de tela ≤ 3 palavras, ≥ 1,2s, sem competir com a legenda
- [ ] Zonas seguras: topo 120px, base 320px, direita inferior 140px livres
- [ ] Fundo quieto; contraste objeto/fundo ≥ 4,5:1 no traço principal

**Áudio/legenda**
- [ ] Legenda palavra a palavra sincronizada; bloco ≤ 4 palavras
- [ ] Voz inteligível em alto-falante de celular a 50% do volume
- [ ] Trilha 12–18 dB abaixo da voz; efeitos discretos
- [ ] Loudness −14 ±1 LUFS, true peak ≤ −1 dBTP

**Entrega**
- [ ] MP4 1080×1920, 30fps, CRF 17, yuv420p, faststart
- [ ] Storyboard aprovado arquivado; mapa de transformações salvo
- [ ] Versão sem legenda queimada, se o cliente for legendar na plataforma
