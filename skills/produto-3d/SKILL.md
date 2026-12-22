---
name: produto-3d
description: Cria vídeo/foto de produto em 3D realista com Blender via Python (bpy) — modelagem procedural ou a partir de referências, materiais PBR, estúdio de luz, giros 360°, vista explodida, raio-X/transparência e export glTF para web/AR. Use quando o usuário pedir "produto em 3D", "render do produto", "giro 360", "vista explodida", "exploded view", "raio-X do produto", "mockup 3D", "modelo glTF/GLB", packshot animado ou apresentação de produto sem filmar de verdade.
---

# Produto 3D — Blender por código

Produto renderizado em 3D de verdade (Blender/Cycles ou Eevee, dirigido por script Python): gira, abre em vista explodida, fica transparente em raio-X, pousa num estúdio de luz limpo. Serve para lançamento, página de produto, anúncio e AR — sem estúdio físico e com controle total de ângulo, luz e material.

## Quando usar / quando não usar

- **Use** para: packshot animado, giro 360°, explodida de peças internas, raio-X, variações de cor/material, hero shot para e-commerce, modelo GLB para site/AR.
- **Não use** para: roupa vestida em pessoa (tecido em corpo é outro pipeline), produto cuja graça é textura orgânica imprevisível (comida), ou quando uma foto real boa já existe e só falta fundo — aí é recorte, não 3D.

## Perguntas mínimas (só o que falta)

1. Qual o produto e você tem referência? (foto de frente/lado, medidas, logo/rótulo) — sem referência, modelo vira "genérico parecido".
2. O que o vídeo mostra? (giro, explodida, raio-X, zoom em detalhe, troca de cor — escolha 1 principal + 1 apoio)
3. Formato e duração? (padrão: 9:16, 12–15s; foto: 4:5 ou 1:1)
4. Fundo/estúdio: limpo claro, escuro dramático ou cor da marca? (padrão: cinza suave com sombra de contato)

## Regras de ouro

1. **Referência manda.** Proporção errada = produto errado, por melhor que seja o render. Trabalhe com medidas reais (cm) e fotos ortográficas quando existirem.
2. **Silhueta primeiro, detalhe depois.** Se o contorno não reconhece o produto, nenhum material salva.
3. **Material PBR honesto:** roughness e metallic fisicamente plausíveis; plástico brilhante demais e metal espelhado demais são os dois erros clássicos.
4. **Luz de estúdio, não sol:** 3 pontos (principal, preenchimento, recorte) + sombra de contato suave. Produto flutuando sem sombra parece adesivo.
5. **Storyboard/frames de aprovação antes do render final.** Cycles a 1080×1920 pode levar minutos por frame; descubra o erro no preview Eevee.
6. **Um movimento principal por vez.** Girar + explodir + zoom + trocar cor ao mesmo tempo = ninguém entende nada.

## Workflow

### 1. Levantamento do produto

- Colete: fotos (frente, lado, topo, detalhe), medidas reais (L×A×P em cm), cores exatas (hex da marca), logo/rótulo em PNG/SVG, materiais (fosco/brilhante, metal, vidro, tecido).
- Decomponha em peças: corpo, tampa, botão, rótulo, base, parafusos, internos (se houver explodida/raio-X). Cada peça = objeto separado com nome claro (`corpo`, `tampa`, `motor`, `bateria`...). Explodida sem peças separadas não existe.
- Defina o eixo da explodida (geralmente o eixo de montagem real do produto) e a ordem de saída das peças.

### 2. Modelagem procedural (bpy)

Estratégia por tipo de produto:

- **Formas de revolução** (garrafa, pote, copo, frasco): perfil 2D + Screw modifier ou `spin`. É o caminho mais rápido e limpo.
- **Caixas e eletrônicos:** cubo com Bevel (largura 2–8mm, 3–4 segmentos) + cortes booleanos para telas, portas e botões. Bevel em tudo: aresta viva não existe em produto real e mata o realismo da luz.
- **Orgânicos suaves** (fone, mouse, tênis simplificado): subdivisão a partir de caixa blocada, espelho no eixo X.
- **Rótulo/estampa:** plano curvo conformado à superfície (Shrinkwrap) ou UV do corpo com a arte do rótulo como textura. Arte em resolução ≥ 2048px no lado maior.
- **Detalhes que vendem:** friso, rosca de tampa (hélice simples), logo em relevo (extrusão de 0,5–1mm), parafusos (cilindro + fenda), grade de alto-falante (array de furos via textura de alpha, não geometria).

Escala real em metros no Blender (produto de 20cm = 0,20). Câmera e luz se comportam melhor em escala real.

### 3. Materiais PBR

Principled BSDF para tudo. Valores de partida (ajuste no preview):

| Material | Base color | Metallic | Roughness | Extra |
|----------|-----------|----------|-----------|-------|
| Plástico fosco | cor do produto | 0 | 0,45–0,65 | — |
| Plástico brilhante | cor do produto | 0 | 0,15–0,30 | clearcoat 0,3 |
| Alumínio escovado | #c8ccd2 | 1 | 0,35–0,50 | anisotropia se disponível |
| Aço polido/cromo | #ffffff | 1 | 0,05–0,15 | — |
| Vidro | #ffffff | 0 | 0,03–0,08 | transmission 1, IOR 1,5, espessura real |
| Borracha/silicone | cor escura | 0 | 0,80–0,95 | — |
| Tecido/malha | cor + textura | 0 | 0,90 | bump de trama, sheen 0,5 |
| Papel/cartão | cor do rótulo | 0 | 0,70–0,85 | textura da arte |
| LED/luz própria | cor da luz | 0 | — | emission 2–8 |

- **Texturas:** quando houver (rótulo, trama, escovado), gere proceduralmente (Noise/Voronoi/Wave) ou use a arte fornecida. Bump sutil (0,1–0,3) vende material; bump forte vira casca de laranja.
- **Variações de cor:** mesmo material, troca só do base color via keyframe ou renders separados — não remodele.

### 4. Estúdio de luz

Setup padrão de packshot (funciona para 90% dos produtos):

- **Fundo infinito (cyclorama):** plano que curva para a parede (perfil em L com raio generoso), material fosco na cor do fundo. Sem quina visível.
- **Luz principal:** Area light grande (1,5–3× o produto) a 45° lateral e acima, potência para expor sem estourar.
- **Preenchimento:** Area light oposta, 30–50% da principal, ou rebatedor branco.
- **Recorte (rim):** luz atrás/acima para desenhar a silhueta, essencial em fundo escuro e produto escuro.
- **Sombra de contato:** Cycles com chão recebendo sombra; se o fundo for transparente (alpha), use Shadow Catcher.
- **Reflexo no chão** (produto premium): chão com roughness 0,15–0,3 e metallic 0 — reflexo borrado, nunca espelho perfeito.

Mundo (World) com cor neutra fraca ou HDRI de estúdio em intensidade baixa (0,3–0,8) só para reflexos plausíveis em metal/vidro.

### 5. Câmera e animação

Movimentos que funcionam (escolha 1 principal):

- **Giro 360°:** produto gira no eixo vertical (ou câmera orbita), 8–12s por volta, ease-in-out nas pontas se for ida-e-volta; velocidade constante se for loop.
- **Explodida:** peças se afastam ao longo do eixo de montagem em sequência (stagger de 4–8 frames entre peças), param 1–1,5s, e voltam montando. Linhas-guia finas (curvas) ligando as peças vendem o diagrama técnico.
- **Raio-X:** casca externa vira transparente (alpha 0,12–0,25, ou wireframe + fresnel) revelando internos coloridos; pode combinar com explodida parcial.
- **Zoom de detalhe:** câmera aproxima de um detalhe (botão, textura, logo) com foco raso (f/2.8–f/4 simulado) e volta.
- **Hero reveal:** produto entra girando e pousa de frente; luz acende em sequência. Bom para abertura de anúncio.

Câmera: lente 50–85mm equivalente (produto não distorce), altura levemente acima do centro, produto ocupando 60–80% do quadro. Keyframes com interpolação Bézier suave; nada de movimento linear robótico, exceto giro-loop.

### 6. Storyboard / frames de aprovação (obrigatório)

Renderize **frames-chave em Eevee, metade da resolução**: início, meio de cada movimento, ponto máximo da explodida/raio-X, frame final.

```bash
blender -b produto.blend -P storyboard.py   # renderiza frames 1, 60, 120, 180, 240 em Eevee 50%
montage storyboard/*.png -tile 5x1 -geometry +8+8 storyboard/contato.png
```

Aprove com o usuário: proporção, cor, leitura da explodida, enquadramento. Só depois o render final.

### 7. Render final

- **Eevee** para: fundo limpo, plástico/metal simples, prazo curto. Rápido (segundos/frame), 95% do visual.
- **Cycles** para: vidro, líquido, reflexo complexo, hero shot fotográfico. Amostras 128–512 com denoiser (OpenImageDenoise); ruído residual em sombra é o defeito nº 1 — suba amostras ou aceite denoise mais forte.
- Renderize **sequência de PNG** (não vídeo direto): se cair no frame 200, você não perde os 199.

```bash
# render da animação (frames 1–360, 12s a 30fps)
blender -b produto.blend -o //frames/#### -F PNG -s 1 -e 360 -a

# montar vídeo com trilha/efeitos
ffmpeg -framerate 30 -i frames/%04d.png -i audio.wav -shortest \
  -c:v libx264 -pix_fmt yuv420p -crf 16 -preset slow \
  -c:a aac -b:a 192k -movflags +faststart produto-3d.mp4
```

Tempo de referência: Eevee 1080×1920 ≈ 1–4s/frame; Cycles 256 amostras ≈ 20–90s/frame conforme GPU/CPU. Filme de 360 frames em Cycles pode passar de 3h — planeje ou use Eevee.

### 8. Export glTF/GLB (web e AR)

Quando pedirem modelo para site, visualizador 3D ou AR:

```python
import bpy
bpy.ops.export_scene.gltf(
    filepath='produto.glb',
    export_format='GLB',
    export_apply=True,          # aplica modificadores
    export_yup=True,            # padrão glTF
    export_animations=True,     # inclui giro/explodida se animados
)
```

- Aplique escala/rotação antes de exportar; origem no centro da base do produto.
- Texturas embutidas no GLB, máx. 2048px; alvo de arquivo ≤ 10 MB para web (≤ 5 MB ideal).
- Materiais só Principled com mapas padrão (base color, roughness, metallic, normal) — nós procedurais complexos não exportam; faça bake se precisar.
- Confira o GLB num visualizador (ex.: model-viewer) antes de entregar: escala, orientação e cor.

### 9. QC com números

- [ ] Proporção confere com as medidas reais (±2%)
- [ ] Silhueta reconhecível em miniatura (200px)
- [ ] Sem aresta viva sem bevel nos destaques de luz
- [ ] Sombra de contato presente e suave; produto "pousado"
- [ ] Cor do produto bate com o hex da marca (amostre o render)
- [ ] Explodida: peças não se atravessam; ordem de montagem faz sentido
- [ ] Raio-X: internos legíveis, casca não vira névoa
- [ ] Sem ruído de Cycles visível em 100% (ou denoise aceitável)
- [ ] Loop perfeito se for giro 360° (frame final = frame inicial)
- [ ] Loudness −14 LUFS / pico ≤ −1 dBTP se houver áudio

## Specs de saída

| Destino | Resolução | FPS | Duração | Observação |
|---------|-----------|-----|---------|------------|
| Reels/TikTok | 1080×1920 (9:16) | 30 | 10–15s | produto 65–80% do quadro |
| YouTube/anúncio | 1920×1080 (16:9) | 30 | 12–30s | espaço lateral p/ texto |
| E-commerce foto | 2000×2000 (1:1) | — | — | fundo branco puro se a loja exigir |
| Feed foto | 1080×1350 (4:5) | — | — | hero shot |
| Web/AR | GLB ≤ 10 MB | — | — | texturas ≤ 2048px |

## Armadilhas

- **Produto "de brinquedo":** bevel exagerado + roughness alto + luz chapada. Reduza bevel, varie roughness, crie contraste de luz.
- **Metal preto:** metal sem ambiente para refletir fica preto. HDRI fraco ou cartões brancos fora de quadro resolvem.
- **Vidro falso:** transmission sem espessura real (parede dupla) vira bolha. Modele a parede interna ou use truque de alpha para frasco simples.
- **Explodida confusa:** peças saindo em eixos diferentes sem ordem. Um eixo principal, stagger, linhas-guia.
- **Escala errada no GLB:** produto de 20cm virando 20m no AR. Confira unidades e teste no visualizador.
- **Render final sem storyboard:** horas de Cycles para descobrir que a cor estava errada. Eevee preview sempre.
- **Rótulo distorcido:** UV esticada na curva. Confira a arte aplicada em 3 ângulos antes de animar.
- **Fundo com quina:** cyclorama com raio pequeno mostra a dobra. Raio ≥ 2× a altura do produto.

## Arquivos desta skill

- `references/receitas-e-checklist.md` — scripts bpy prontos (cena, estúdio, giro, explodida, raio-X), receitas por tipo de produto, tabela de luz por fundo e checklist completo.
