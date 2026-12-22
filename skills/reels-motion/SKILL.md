---
name: reels-motion
description: Cria Reels animado 9:16 a partir de um roteiro narrado — um objeto central que se transforma em cada substantivo da narração sem corte, com 20 tipos de passagem, 8 entradas de texto, voz sintetizada ou gravada, legenda palavra a palavra sincronizada e trilha. Render em HTML/SVG/Canvas via Chrome headless + ffmpeg. Use quando o usuário pedir "reels animado", "vídeo narrado com animação", "motion graphics pra reels", "objeto que vira as coisas da narração", "vídeo explicativo animado", "legenda palavra a palavra" ou transformar roteiro/texto em vídeo vertical animado.
---

# Reels Motion — O objeto que vira a narração

Reel vertical em que **um único objeto central nunca sai de cena**: a cada substantivo da narração, ele se transforma naquela coisa — o café vira relógio, o relógio vira foguete, o foguete vira gráfico. Sem corte, sem troca de cenário: a continuidade é o truque que segura o dedo. Por cima: voz, legenda palavra a palavra e trilha.

Pipeline: roteiro → storyboard de transformações → HTML/SVG/Canvas com timeline determinística → Chrome headless frame a frame → ffmpeg com voz + trilha.

## Quando usar / quando não usar

- **Use** para: explicar ideia/produto em 20–45s, storytelling de marca, lista narrada ("3 erros que..."), curiosidade/história curta, anúncio animado sem filmar.
- **Não use** para: depoimento/pessoa falando (filme real), produto fotorrealista (produto-3d), texto longo lido na tela (legenda acompanha a voz, não substitui).

## Perguntas mínimas (só o que falta)

1. Qual o roteiro/narração? (se não tiver, peça o tema e proponha um de 60–90 palavras ≈ 25–35s)
2. Voz: gravada por você, sintetizada (TTS) ou só legenda + trilha? (padrão: TTS pt-BR)
3. Estilo visual: fundo claro ou escuro, cor de destaque, objeto desenhado em linha ou cheio? (padrão: fundo escuro, traço grosso, 1 cor de destaque + branco)
4. CTA final: seguir, comentar palavra, link na bio? (um só)

## Regras de ouro

1. **Um objeto, zero corte.** Toda troca é transformação (morph, giro, desmonte, redesenho). Se precisar "cortar", a passagem está mal escolhida.
2. **Cada substantivo forte vira forma.** Substantivo abstrato ("sucesso", "tempo") ganha metáfora visual combinada antes (tempo = relógio/ampulheta).
3. **A transformação acontece NA palavra.** O objeto começa a virar ~150ms antes do substantivo e trava quando ele é dito. Antes = spoiler; depois = atraso.
4. **Legenda palavra a palavra, sempre.** 70%+ assiste sem som no início; legenda é o roteiro visível. Palavra atual destacada.
5. **Storyboard aprovado antes do render.** Um frame por substantivo; se a sequência não conta a história muda, não conta com voz.
6. **Determinismo:** a cena é função pura de `t`. Mesmo `t`, mesmo frame — no preview e no render.

## Workflow

### 1. Roteiro cronometrado

- Ritmo de narração: **2,4–2,8 palavras/segundo** em pt-BR animado (mais rápido que conversa, sem atropelar). 30s ≈ 75 palavras; 45s ≈ 115.
- Frases curtas, um substantivo visual a cada 1,5–3s. Se passar 4s sem transformação, o olho cansa: quebre a frase ou adicione gesto do objeto (pulso, giro, zoom).
- Gancho nos 3 primeiros segundos: primeira frase já com objeto em movimento e promessa ("Isso aqui já foi proibido em 12 países."). Nada de "oi, pessoal".
- CTA único nos últimos 3s, com o objeto virando a forma final (logo, seta, coração).

### 2. Mapa de transformações (storyboard textual)

Tabela obrigatória antes de animar:

| Tempo | Fala (trecho) | Substantivo | Objeto vira | Passagem | Texto na tela |
|-------|---------------|-------------|-------------|----------|---------------|
| 0,0s | "Isso aqui…" | — | xícara de café | entrada: queda + squash | — |
| 2,1s | "…já foi proibido…" | proibido | placa de proibido | redesenho do contorno | "PROIBIDO" carimbo |
| 4,3s | "…em 12 países" | países | globo | morph circular | "12" contador |
| … | … | … | … | … | … |

Cada objeto é um desenho SVG simples (paths) ou forma de Canvas: traço grosso (6–10px a 1080 de largura), cantos arredondados, no máximo 3 cores. Ícone detalhado não lê em 0,5s de transformação; silhueta clara lê.

### 3. As 20 passagens (transformações sem corte)

Escolha pela relação entre as duas formas. Duração típica 0,45–0,8s, easing `cubic-bezier(.65,0,.25,1)` ou spring leve.

1. **Morph de contorno** — path A interpola para path B (mesmo nº de pontos). O clássico; exige preparar os paths com pontos correspondentes.
2. **Redesenho (draw-on)** — o traço se apaga desenhando de volta e redesenha a nova forma. Ótimo para objetos de linha.
3. **Giro de moeda** — objeto gira no eixo Y (scaleX 1→0→1) e troca no meio, quando está "de perfil". Esconde qualquer troca.
4. **Flip vertical** — igual, no eixo X; bom para seta que vira gráfico subindo.
5. **Squash & stretch** — amassa (scaleY 0,6) e estica revelando a nova forma. Cômico, infantil, comida.
6. **Explosão em peças** — objeto se parte em 5–9 fragmentos que voam e remontam como a nova forma.
7. **Desmonte ordenado** — peças saem em sequência (tampa, corpo, base) e voltam como outro objeto. Técnico, produto.
8. **Derretimento** — forma escorre (deslocamento vertical com ruído) e se solidifica na nova. Líquido, calor, tempo.
9. **Inflar/desinflar** — escala com overshoot elástico; troca no pico do inchaço. Balão, preço, número grande.
10. **Zoom através** — câmera mergulha num detalhe (furo, olho, tela) que vira a cena/objeto seguinte. Transição de escala.
11. **Zoom out revelador** — o objeto era parte de algo maior; afasta e revela. "Isso é só a ponta."
12. **Traço que vira corda** — o contorno se solta como linha única e se enrola na nova forma. Elegante, assinatura.
13. **Partículas** — objeto se dissolve em pontos e recompõe (ponte com a skill filme-epico, em miniatura).
14. **Pixel/glitch** — quebra em blocos digitais e remonta. Tech, dados, erro.
15. **Origami** — dobras planas (triângulos) giram e formam o novo objeto. Papel, ideia, avião.
16. **Líquido em recipiente** — nível sobe/desce e o conteúdo assume a nova silhueta. Bebida, tanque, bateria.
17. **Sombra que vira objeto** — a sombra no chão ganha forma nova e o objeto "sobe" dela. Mistério, reveal.
18. **Carimbo/impacto** — objeto cai com squash, poeira/anel de impacto, e ao levantar é outro. Ênfase, proibido, preço.
19. **Espiral/redemoinho** — gira encolhendo para o centro e sai girando como nova forma. Hipnótico, transição de tema.
20. **Crescimento orgânico** — brota de um ponto com ramificações até a forma final (planta, rede, gráfico de barras subindo).

Regra de variedade: **não repita a mesma passagem 2× seguidas**; reserve morph/redesenho para as trocas importantes e giro de moeda para as difíceis.

### 4. As 8 entradas de texto

Texto de apoio (palavra-chave, número, rótulo) — nunca a frase inteira, isso é a legenda:

1. **Carimbo** — escala 1,6→1 com impacto e leve rotação (−3°). "PROIBIDO", "GRÁTIS".
2. **Contador** — número sobe até o valor (0→12, 0→1.000.000) em 0,6–1,0s. Dados.
3. **Máquina de escrever** — letras surgem em sequência rápida com cursor. Tech, citação.
4. **Deslize com máscara** — texto sobe de trás de uma linha invisível. Limpo, editorial.
5. **Pop elástico** — escala 0→1,15→1, letra a letra com stagger de 30ms. Energia, lista.
6. **Traço sublinhado** — palavra surge e um traço desenhado à mão sublinha. Ênfase calma.
7. **Faixa/etiqueta** — retângulo de cor entra deslizando e o texto vem dentro. Preço, categoria.
8. **Letras que caem** — cada letra cai com bounce curto e assenta. Lúdico, infantil.

Texto na tela: caixa-alta, peso 800, 64–110px a 1080 de largura, máx. 3 palavras. Fica ≥ 1,2s ou até a próxima transformação.

### 5. Voz e sincronia

- **Voz gravada:** peça áudio limpo (celular perto da boca, ambiente sem eco). Transcreva com timestamps por palavra (Whisper: `whisper audio.wav --model small --language pt --word_timestamps True`).
- **TTS:** gere por frase (não o texto inteiro de uma vez) para controlar pausas; voz pt-BR natural, velocidade 1,0–1,08×. Junte com silêncios de 120–250ms entre frases.
- **Mapa de sincronia:** do timestamp de cada substantivo sai o instante da transformação (início = palavra − 0,15s) e da legenda.
- Sem voz (só legenda + trilha): o tempo de leitura manda — 2,2 palavras/s na legenda e transformação no substantivo igual.

### 6. Legenda palavra a palavra

- Blocos de **2–4 palavras** por vez, fonte pesada, contorno/sombra para ler sobre qualquer fundo.
- **Palavra atual destacada** (cor de destaque ou escala 1,08) no instante em que é falada — é isso que prende o olho.
- Posição: terço inferior, mas acima da UI do Reels: baseline entre 68–78% da altura (1080×1920: y ≈ 1350–1480). Nunca atrás dos botões laterais (margem direita de 140px).
- Sem pontuação pesada; caixa mista ou alta conforme o estilo, consistente o vídeo todo.

### 7. Trilha e efeitos

- Trilha instrumental em loop, energia compatível, **12–18 dB abaixo da voz**; ducking leve nos impactos.
- Efeitos pontuais (whoosh na transformação, pop no texto, clique no contador) a −18/−24 dB: tempero, não prato.
- Loudness final: **−14 LUFS, true peak ≤ −1 dBTP**; voz inteligível em alto-falante de celular é o critério.

### 8. Storyboard / frames de aprovação (obrigatório)

Um frame por substantivo (objeto já transformado) + frame do gancho + frame do CTA:

```bash
node render.mjs --storyboard --out storyboard/   # usa os tempos do mapa
montage storyboard/*.png -tile 6x1 -geometry +6+6 storyboard/contato.png
```

Aprove sequência, legibilidade dos objetos e texto. Só depois renderize tudo.

### 9. Render (HTML/SVG/Canvas + Chrome headless)

A cena é uma página HTML com timeline em JS: `renderFrame(t)` desenha o instante `t` (objeto, passagem em curso, texto, legenda) sem relógio real. SVG para objetos de traço (paths interpoláveis), Canvas para partículas/efeitos, DOM/CSS só para texto se o layout for simples — misturar é permitido, mas tudo dirigido pelo mesmo `t`.

```bash
npm i puppeteer-core        # uma vez; usa o Chrome instalado

node render.mjs --width 1080 --height 1920 --fps 30 --duration 32 --out frames/

ffmpeg -framerate 30 -i frames/%05d.png -i voz.wav -i trilha.wav \
  -filter_complex "[1:a]loudnorm=I=-16:TP=-1.5[voz];[2:a]volume=-16dB[trilha];[voz][trilha]amix=inputs=2:duration=first[a]" \
  -map 0:v -map "[a]" -shortest \
  -c:v libx264 -pix_fmt yuv420p -crf 17 -preset slow \
  -c:a aac -b:a 192k -movflags +faststart reels-motion.mp4
```

- Easing e springs como funções puras de `t` (nada de animação CSS com relógio próprio).
- Fontes aguardadas (`document.fonts.ready`) antes do frame 0.
- 30fps basta; 60fps só se houver morph muito rápido (dobra o render).

### 10. QC com números

- [ ] Gancho visual em movimento já no frame 0–15 (0,5s)
- [ ] Cada transformação trava ±100ms do substantivo falado
- [ ] Nenhum intervalo > 4s sem transformação ou gesto
- [ ] Legenda: palavra destacada sincronizada; bloco ≤ 4 palavras; fora da zona de UI
- [ ] Objeto legível em miniatura (270×480) em todos os frames-chave
- [ ] Passagem repetida nunca 2× seguidas
- [ ] Voz inteligível no alto-falante do celular; loudness −14 ±1 LUFS
- [ ] CTA único, últimos 3s, objeto na forma final
- [ ] Duração conforme roteiro; sem cauda morta > 0,5s no fim

## Specs de saída

| Destino | Resolução | FPS | Duração | Observação |
|---------|-----------|-----|---------|------------|
| Reels/TikTok/Shorts | 1080×1920 (9:16) | 30 | 20–45s | zonas de UI respeitadas |
| Feed | 1080×1350 (4:5) | 30 | 20–40s | objeto maior, legenda idem |
| YouTube | 1920×1080 (16:9) | 30 | 30–90s | objeto à esquerda, texto à direita |

Zonas seguras 9:16 (1080×1920): topo 120px livres, base 320px livres (legenda da plataforma + botões), direita 140px livres na metade inferior.

## Armadilhas

- **Objeto detalhado demais:** ícone com 20 traços não lê transformando. Simplifique até a silhueta contar.
- **Morph entre paths incompatíveis:** nº de pontos diferente = interpolação torta. Reamostre os dois paths para o mesmo nº de pontos antes.
- **Transformação atrasada:** começar na palavra é tarde; comece 150ms antes para travar nela.
- **Legenda atrasada/adantada:** sincronize pela palavra, não pela frase; confira 3 pontos do vídeo com fone.
- **Texto de tela competindo com legenda:** texto de tela é palavra-chave; se repete a legenda inteira, um dos dois sai.
- **Trilha brigando com a voz:** se precisa "prestar atenção" para entender, a trilha está alta. −16 dB é o ponto de partida, não o teto.
- **Roteiro longo demais:** 60s de animação = ~150 palavras e ~25 transformações. Se o tema pede isso, divida em parte 1/2.
- **Fundo que distrai:** gradiente animado + objeto + legenda = ruído. Fundo quieto, objeto protagonista.

## Arquivos desta skill

- `references/receitas-e-checklist.md` — biblioteca de objetos por substantivo/metáfora, receitas de implementação das passagens e entradas, esqueleto de código da timeline e checklist completo.
