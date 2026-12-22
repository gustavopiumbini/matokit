---
name: corte-automatico
description: Edita vídeo falado removendo silêncios, engasgos, repetições e tomadas ruins a partir da transcrição com timestamps por palavra (Whisper), com legenda no ritmo da fala, zoom escondendo corte e limpeza de áudio. Use quando o usuário mandar um bruto de talking-head, podcast, aula, depoimento ou anúncio e pedir "corta os silêncios", "tira os erros", "escolhe a melhor tomada", "edita esse vídeo", "deixa enxuto", "jump cut", "remove as pausas" ou entregar um roteiro para conferir contra o áudio.
---

# Corte Automático

Transforma um bruto falado em um corte enxuto: só o que foi dito certo, uma vez, sem respiro morto — e prova isso conferindo o resultado contra o roteiro/transcrição.

## Entradas necessárias

- Vídeo bruto (mp4/mov/mkv) ou áudio (wav/mp3/m4a). Se vier só áudio, o fluxo é o mesmo sem a parte visual.
- Opcional, mas muda o jogo: **roteiro/texto pretendido**. Com ele, dá para detectar palavra trocada, frase pulada e repetição com precisão.
- Formato de saída desejado (padrão: mesmo do bruto; vertical 1080x1920 se for Reels/TikTok/Shorts).

Se faltar o arquivo, peça. Não invente conteúdo falado.

## Pré-requisitos

```bash
ffmpeg -version          # >= 5
python3 -c "import faster_whisper" || pip install faster-whisper
# alternativa: openai-whisper (pip install openai-whisper) — mais lento, mesma saída
```

Modelo recomendado: `large-v3` para pt-BR com sotaque/ruído; `medium` se a máquina for fraca; `small` só para rascunho de timing.

## Workflow

### 1. Extrair áudio de trabalho e transcrever com palavra a palavra

```bash
mkdir -p trabalho && ffmpeg -y -i bruto.mp4 -vn -ac 1 -ar 16000 trabalho/audio.wav
```

```python
# trabalho/transcrever.py
from faster_whisper import WhisperModel
import json, sys
modelo = WhisperModel("large-v3", device="auto", compute_type="auto")
segmentos, info = modelo.transcribe(
    "trabalho/audio.wav", language="pt", word_timestamps=True,
    vad_filter=True, beam_size=5,
    initial_prompt="Transcrição fiel, com pontuação.")  # troque por termos do nicho
palavras = []
for s in segmentos:
    for w in s.words:
        palavras.append({"palavra": w.word.strip(), "inicio": round(w.start,3),
                         "fim": round(w.end,3), "confianca": round(w.probability,3)})
json.dump(palavras, open("trabalho/palavras.json","w"), ensure_ascii=False, indent=1)
print(f"{len(palavras)} palavras, idioma={info.language} ({info.language_probability:.2f})")
```

Guarde `palavras.json`: ele é a fonte da verdade de todos os cortes e da legenda.

### 2. Detectar silêncios reais (não confiar só no Whisper)

O Whisper "cola" palavras e esconde pausas. Meça o silêncio no sinal:

```bash
ffmpeg -i trabalho/audio.wav -af silencedetect=noise=-38dB:d=0.25 -f null - 2>&1 \
  | grep -E "silence_(start|end)" > trabalho/silencios.txt
```

Ajuste o limiar ao ruído de fundo: grave 1s de "silêncio" do ambiente e use ~6 dB acima dele. Limiar alto demais corta consoante fraca (f, s, ch); baixo demais não corta nada.

### 3. Montar a lista de trechos que ficam (EDL)

Regras padrão (ajuste com o usuário se o estilo for outro):

| Situação | Ação |
|---|---|
| Silêncio > 0,45 s entre frases | Encurtar para 0,18–0,25 s (respiro natural) |
| Silêncio dentro da frase > 0,35 s | Encurtar para 0,12 s |
| Palavra repetida ("eu eu eu fui") | Manter só a última ocorrência completa |
| Frase reiniciada (mesmo começo dito 2x) | Manter a versão completa/mais confiante |
| Engasgo, "ééé", "tipo assim" solto | Remover se não carregar sentido |
| Tomada errada seguida de correção ("não, peraí") | Remover erro + marcador de correção |
| Risada/reação intencional | Manter, encurtando só as bordas |

Detecção programática de repetição/reinício sobre `palavras.json`:

```python
# trabalho/edl.py — gera trechos.json [{inicio, fim, motivo}]
import json, re
palavras = json.load(open("trabalho/palavras.json"))
def norm(p): return re.sub(r"[^\wà-ÿ]", "", p.lower())
remover = set()
# palavra repetida em sequência
for i in range(len(palavras)-1):
    if norm(palavras[i]["palavra"]) == norm(palavras[i+1]["palavra"]) and norm(palavras[i]["palavra"]):
        remover.add(i)
# reinício de frase: 3+ palavras iguais reaparecendo em até 6 s
for i in range(len(palavras)):
    for j in range(i+3, min(i+40, len(palavras))):
        if palavras[j]["inicio"] - palavras[i]["inicio"] > 6: break
        if [norm(p["palavra"]) for p in palavras[i:i+3]] == [norm(p["palavra"]) for p in palavras[j:j+3]]:
            remover.update(range(i, j)); break
print(f"{len(remover)} palavras marcadas para remoção: "
      + " ".join(palavras[i]["palavra"] for i in sorted(remover)))
json.dump(sorted(remover), open("trabalho/remover.json","w"))
```

**Revisão humana do plano antes de renderizar:** mostre ao usuário a lista do que sai (trecho + motivo + duração economizada). Corte errado em fala é o erro mais caro de desfazer depois do render.

### 4. Melhor tomada (quando há várias tentativas da mesma frase)

Pontue cada tentativa: confiança média do Whisper, ausência de engasgo, ritmo (palavras/s próximo da média do vídeo), energia de áudio sem clipping. Escolha a maior pontuação; em empate, a última (costuma ser a intencional). Registre a escolha no relatório.

### 5. Cortar com margem e crossfade de áudio

Nunca corte exatamente no timestamp da palavra: o Whisper atrasa ~50–100 ms. Use margem de **80 ms antes** e **60 ms depois** de cada trecho, e micro-crossfade de 10–20 ms nas emendas para não estalar.

```python
# trabalho/cortar.py — lê trechos.json e gera o vídeo cortado
import json, subprocess
trechos = json.load(open("trabalho/trechos.json"))  # [{"inicio":..,"fim":..}]
partes_v, partes_a, filtros = [], [], []
for i, t in enumerate(trechos):
    filtros.append(f"[0:v]trim={t['inicio']}:{t['fim']},setpts=PTS-STARTPTS[v{i}]")
    filtros.append(f"[0:a]atrim={t['inicio']}:{t['fim']},asetpts=PTS-STARTPTS,"
                   f"afade=t=in:d=0.015,afade=t=out:st={t['fim']-t['inicio']-0.015}:d=0.015[a{i}]")
    partes_v.append(f"[v{i}]"); partes_a.append(f"[a{i}]")
n = len(trechos)
filtros.append("".join(f"{v}{a}" for v, a in zip(partes_v, partes_a)) + f"concat=n={n}:v=1:a=1[v][a]")
subprocess.run(["ffmpeg","-y","-i","bruto.mp4","-filter_complex",";".join(filtros),
                "-map","[v]","-map","[a]","-c:v","libx264","-crf","18","-preset","medium",
                "-c:a","aac","-b:a","192k","trabalho/cortado.mp4"], check=True)
```

Para muitos trechos (>60), o `filter_complex` fica gigante: gere segmentos individuais e junte com o demuxer `concat` (arquivo de lista), re-encodando só no final.

### 6. Zoom escondendo o corte (jump cut disfarçado)

Em talking-head, alternar escala a cada emenda esconde o salto de cabeça: trecho ímpar em 100%, par em 108–115% (crop centralizado no rosto). Se houver detecção de rosto, centre o crop nele; senão, centro do quadro com leve deslocamento para cima.

```bash
# dentro do filtro de cada trecho par:
crop=iw/1.12:ih/1.12:(iw-iw/1.12)/2:(ih-ih/1.12)/3,scale=1080:1920
```

Regra: zoom muda **no corte**, nunca durante a frase (a menos que seja punch-in de ênfase pedido à parte). Não passar de ~120% para não degradar.

### 7. Limpeza de áudio

Ordem importa: primeiro remover ruído, depois equalizar, depois comprimir, por último normalizar.

```bash
ffmpeg -y -i trabalho/cortado.mp4 -af "\
afftdn=nf=-25, \                         # redução de ruído estacionário (ventilador, chiado)
highpass=f=80, \                         # tira grave de mesa/ar-condicionado
equalizer=f=3000:width_type=o:width=1:g=2, \  # presença/inteligibilidade
acompressor=threshold=-18dB:ratio=3:attack=5:release=120, \
loudnorm=I=-14:TP=-1.5:LRA=11" \        # padrão redes sociais (-14 LUFS)
-c:v copy -c:a aac -b:a 192k saida.mp4
```

Se houver eco de sala, `afftdn` não resolve: tente `arnndn` com modelo RNNoise, ou aceite e avise o usuário — eco removido à força vira voz de robô.

### 8. Legenda no ritmo da fala

Reaproveite `palavras.json` **remapeado** para a nova timeline (subtraia o tempo removido antes de cada palavra). Agrupe em blocos de 2–4 palavras ou ~1,2 s, quebrando em pontuação. Gere `.srt` (compatível) e, se for queimar na tela, `.ass` com estilo (fonte, contorno, destaque da palavra atual — karaokê `\k`).

```python
# remapear: novo_tempo = tempo_original - soma(durações removidas antes dele)
```

Queimar legenda (opcional, pergunte): `ffmpeg -i saida.mp4 -vf "ass=legenda.ass" ...`. Entregue sempre também o `.srt` solto.

### 9. Conferência final contra o roteiro (obrigatória)

Transcreva o **arquivo final** de novo e compare com o roteiro (ou com a transcrição limpa esperada):

```bash
ffmpeg -y -i saida.mp4 -vn -ac 1 -ar 16000 trabalho/final.wav
python3 trabalho/transcrever.py   # apontando para final.wav
```

Compare palavra a palavra (diff normalizado). Critérios de aprovação:
- Nenhuma palavra do roteiro faltando ou duplicada.
- Nenhuma palavra cortada no meio (confiança despenca ou palavra some na nova transcrição).
- Duração final = soma dos trechos ± 0,2 s.
- Loudness integrada entre -15 e -13 LUFS, true peak ≤ -1 dBTP (`ffmpeg -i saida.mp4 -af loudnorm=print_format=json -f null -`).

Se o diff apontar problema, volte ao EDL — não "conserte" no render.

## Specs de saída padrão

- Vídeo: H.264, CRF 18, preset medium, fps do bruto (não inventar 60), `yuv420p`, faststart (`-movflags +faststart`).
- Áudio: AAC 192k, 48 kHz, -14 LUFS / -1,5 dBTP.
- Entregáveis: `saida.mp4`, `legenda.srt`, relatório curto (duração antes/depois, nº de cortes, o que foi removido e por quê).

## Armadilhas

- **Cortar respiração toda** deixa a fala robótica e cansativa. Respiro curto fica.
- **Whisper alucina** em silêncio longo ("obrigado por assistir" fantasma): por isso VAD ligado e conferência com `silencedetect`.
- **Timestamp atrasado**: sem margem, come o ataque da consoante ("p", "t", "c"). Margem de 80 ms resolve.
- **Música de fundo no bruto**: corte seco na música denuncia a emenda; use crossfade mais longo (100–200 ms) ou trate a música em trilha separada.
- **Dois falantes**: não remover a pausa de quem está ouvindo se a reação importa; em podcast, corte por trilha quando houver trilhas separadas.
- **Não prometer** "removi todos os erros" sem a conferência do passo 9. Mostre o diff.

## Referências

- `references/receitas-ffmpeg.md` — comandos prontos (silêncio, loudness, zoom, legenda queimada).
- `references/checklist-qc.md` — checklist de conferência antes de entregar.
