---
name: clonar-estilo
description: Mede o estilo de um vídeo de referência (ritmo de cortes, zoom, movimento de câmera, legenda, cor, grão, música e volume) e aplica os mesmos parâmetros no material do usuário, verificando com números. Use quando o usuário mandar um vídeo/link de referência e pedir "edita igual a esse", "clona esse estilo", "quero esse mesmo ritmo/legenda/cor", "faz no estilo do fulano" ou enviar referência + bruto para replicar a linguagem visual/sonora.
---

# Clonar Estilo

Estilo não se copia no olho: se mede. Esta skill extrai os parâmetros numéricos da referência, aplica no material do usuário e prova a semelhança comparando os dois com os mesmos instrumentos.

**Limite ético/prático:** replicar linguagem (ritmo, enquadramento, tipografia genérica, paleta) é o objetivo. Não reproduzir marca, logo, vinheta, música protegida ou identidade de outro criador como se fosse do usuário. Se a referência tiver música comercial, aplique uma faixa equivalente em BPM/energia ou peça faixa licenciada ao usuário.

## Entradas

1. Vídeo de referência (arquivo local preferível; link só se der para baixar legalmente o próprio conteúdo do usuário).
2. Material do usuário (bruto já cortado ou para cortar — se precisar de corte de fala, rode antes a skill `corte-automatico`).
3. O que clonar: tudo, ou só legenda / só cor / só ritmo. Se não disser, clone tudo e liste o que foi medido.

## Workflow

### 1. Ficha técnica da referência

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,codec_name \
  -show_entries format=duration -of default=noprint_wrappers=1 referencia.mp4
```

### 2. Medir o ritmo de cortes

Detecção de mudança de cena:

```bash
ffmpeg -i referencia.mp4 -vf "select='gt(scene,0.35)',showinfo" -f null - 2>&1 \
  | grep showinfo | sed -E 's/.*pts_time:([0-9.]+).*/\1/' > trabalho/cortes-ref.txt
```

Se o vídeo for talking-head com jump cuts (mesma cena, salto de cabeça), `scene` não pega: use limiar baixo (0.12) e confira manualmente os frames candidatos, ou detecte descontinuidade de áudio (emenda) + salto de posição do rosto entre frames vizinhos.

Calcule: nº de cortes, duração média/mediana de plano, menor/maior plano, cortes por minuto. É esse perfil que se replica — não os tempos absolutos.

```python
cortes = [float(l) for l in open("trabalho/cortes-ref.txt")]
planos = [b-a for a, b in zip([0]+cortes, cortes+[duracao_total])]
import statistics as st
print(f"planos={len(planos)} média={st.mean(planos):.2f}s mediana={st.median(planos):.2f}s "
      f"min={min(planos):.2f} max={max(planos):.2f} cortes/min={len(cortes)/duracao_total*60:.1f}")
```

### 3. Medir zoom e câmera

Extraia frames no início/meio/fim de alguns planos e compare a escala do rosto/assunto:

```bash
for t in 1 3 5 8 12; do ffmpeg -y -ss $t -i referencia.mp4 -frames:v 1 trabalho/ref-$t.png; done
```

Classifique cada plano: estático / punch-in no corte (salto de escala) / zoom lento contínuo (Ken Burns) / pan / handheld (tremor). Meça a escala relativa entre planos vizinhos (largura do rosto em px ÷ largura do quadro). Registre: escala base, escala do punch-in (ex.: 1,00 ↔ 1,12), velocidade do zoom lento (%/s), direção de pan.

### 4. Medir a legenda

Nos frames: posição (y relativo, ex.: 72% da altura), nº de palavras por bloco, caixa alta ou não, fonte (serifada/sem serifa, peso), cor do texto, contorno/sombra, cor de destaque da palavra ativa, fundo (caixa translúcida ou não), animação (pop, fade, palavra a palavra). Meça tamanho da fonte como % da altura do quadro para escalar certo em qualquer resolução.

Transcreva a referência (Whisper, ver `corte-automatico`) para saber o agrupamento real de palavras por bloco e o tempo de tela de cada bloco.

### 5. Medir cor e grão

```bash
# histograma/estatísticas de cor de um frame representativo
ffmpeg -i trabalho/ref-3.png -vf "signalstats,metadata=print" -f null - 2>&1 | grep -E "YAVG|UAVG|VAVG|YMIN|YMAX"
# cor média
ffmpeg -i trabalho/ref-3.png -vf scale=1:1 -f rawvideo -pix_fmt rgb24 - | xxd -p
```

Registre: temperatura aparente (quente/fria), contraste (YMIN–YMAX), saturação média, pretos levantados ou esmagados, vinheta (compare brilho dos cantos vs centro), grão (compare um patch liso: desvio-padrão alto = grão forte) e nitidez/halação. Transforme em receita ffmpeg, ex.:

```bash
# exemplo: quente, contraste suave, preto levantado, grão leve, vinheta
-vf "eq=contrast=1.05:saturation=1.1:gamma=1.02,colorbalance=rs=.08:gs=.02:bs=-.08,\
curves=all='0/0.04 0.5/0.5 1/0.98',noise=alls=6:allf=t,vignette=PI/5"
```

### 6. Medir música e volume

```bash
ffmpeg -i referencia.mp4 -af loudnorm=print_format=json -f null -   # LUFS, true peak, LRA
```

Identifique: há música sob a voz? Volume relativo (música costuma ficar 18–25 dB abaixo da voz), ducking presente?, SFX nos cortes?, BPM aproximado da trilha (librosa `beat_track` no trecho sem voz, se houver). Não extraia nem reutilize a música da referência se for protegida — replique nível/energia com faixa do usuário.

### 7. Montar a ficha de estilo (entregável intermediário)

Antes de aplicar, apresente a ficha medida em tabela curta e confirme com o usuário o que entra. Exemplo de formato:

| Parâmetro | Referência (medido) | Aplicação no seu vídeo |
|---|---|---|
| Plano médio | 2,4 s (mediana) | cortes a cada ~2–3 s |
| Zoom | punch-in 1,12 alternado | idem |
| Legenda | 3 palavras, caixa alta, y=74%, destaque amarelo | idem |
| Cor | quente, preto levantado, grão leve | receita ffmpeg X |
| Áudio | -14 LUFS, música -20 dB sob a voz | idem |

### 8. Aplicar no material do usuário

- **Ritmo:** se o bruto for fala contínua, os "cortes" viram punch-ins nos tempos que respeitam o perfil medido, sempre em fronteira de frase/palavra (use os timestamps do Whisper — nunca cortar no meio da palavra). Se houver B-roll, distribua os planos conforme a mediana medida.
- **Zoom/câmera:** replique escalas e movimentos medidos (`crop`+`scale` para punch-in; `zoompan` para zoom lento — cuidado: `zoompan` treme em fps baixo; prefira `scale` animado via `crop` com expressão em `t`).
- **Legenda:** gere `.ass` com os parâmetros medidos (posição, tamanho em % da altura, cores, destaque palavra a palavra com `\k` ou eventos separados).
- **Cor/grão:** aplique a receita do passo 5; confira em 3 frames (início/meio/fim) porque luz do bruto pode pedir ajuste fino de exposição antes da receita.
- **Áudio:** loudness final igual ao medido (tipicamente -14 LUFS), música do usuário no mesmo nível relativo, ducking se a referência tinha.

### 9. Verificação com números (obrigatória)

Rode **os mesmos instrumentos** no resultado e compare lado a lado:

- Cortes/min e mediana de plano: dentro de ±20% da referência.
- Escalas de zoom medidas em frames equivalentes.
- Frames lado a lado (referência × resultado) em 3 momentos — mostre ao usuário.
- LUFS/true peak finais vs referência (±1 LU).
- Legenda: palavras/bloco e posição conferidas num frame.

Reporte a tabela "referência × resultado" com os desvios. Se algo ficou fora, ajuste e re-renderize só o necessário.

## Specs de saída

Mesma resolução/fps da referência (ou a pedida pelo usuário), H.264 CRF 18, AAC 192k, faststart. Entregáveis: vídeo final, ficha de estilo (md), tabela de verificação, `.srt`/`.ass` da legenda.

## Armadilhas

- **Jump cut invisível para o detector de cena**: limiar alto subconta cortes em talking-head. Valide com frames.
- **Copiar tempo absoluto** em vez de perfil: referência de 30 s e bruto de 90 s pedem mesmo ritmo, não mesmos segundos.
- **Fonte "parecida" errada**: meça peso/caixa/tamanho antes de escolher; fonte errada denuncia a cópia mais que a cor.
- **Cor sem corrigir exposição primeiro**: receita aplicada sobre bruto escuro/claro demais não bate. Normalize o bruto, depois estilize.
- **Zoompan tremendo**: use crop animado ou renderize em fps maior e reduza.
- **Música da referência**: não reutilizar faixa protegida; replicar BPM/energia/nível com material do usuário.
- **Grão antes da compressão**: grão forte + CRF alto = lama. CRF 18 ou menor quando houver grão.

## Referências

- `references/ficha-de-estilo.md` — modelo de ficha para preencher a cada clonagem.
- `references/receitas-medicao.md` — comandos de medição (cortes, cor, loudness, BPM).
