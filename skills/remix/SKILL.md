---
name: remix
description: Cria remix de uma música a partir do áudio original — detecta BPM e tom, separa a voz (stem), monta intro/subida/drop em funk, phonk, trap, house, lofi ou slowed+reverb, com bateria, 808 e piano no tom da música, entrega stems, wav/mp3 e vídeo cortado na batida. Use quando o usuário mandar uma música e pedir "faz um remix", "versão funk/phonk/trap/house/lofi", "slowed", "acapella", "tira a voz", "coloca um beat nessa música" ou "edita o vídeo na batida".
---

# Remix

Remix de verdade começa por medição: BPM e tom errados fazem qualquer beat soar desafinado e fora do tempo. Esta skill mede, separa, reconstrói no gênero pedido e entrega áudio + vídeo sincronizado.

**Direitos:** remix para uso pessoal/estudo é uma coisa; publicar/distribuir música de terceiros exige autorização dos detentores. Avise isso uma vez, sem sermão, e siga com o trabalho pedido. Não remova marca d'água nem contorne proteção de arquivo.

## Entradas

- Áudio da música (wav/flac/mp3) ou vídeo com a música.
- Gênero alvo: funk (mandelão/150 BPM), phonk, trap, house, lofi, slowed+reverb — ou "surpreende".
- Destino: só áudio, ou áudio + vídeo cortado na batida (aí peça o vídeo/clipes).

## Pré-requisitos

```bash
pip install librosa soundfile numpy
pip install demucs        # separação de stems (voz/instrumental) — baixa modelo na 1ª vez
ffmpeg -version
```

Sem GPU, o Demucs roda em CPU (lento: ~1–3x a duração da faixa). Avise o tempo estimado antes de começar faixa longa.

## Workflow

### 1. Medir BPM, tom e estrutura

```python
import librosa, numpy as np
y, sr = librosa.load("musica.wav", sr=22050, mono=True)
bpm, batidas = librosa.beat.beat_track(y=y, sr=sr, units="time")
print(f"BPM: {float(bpm):.1f}  batidas: {len(batidas)}  1ª batida: {batidas[0]:.3f}s")
# tom: cromagrama médio → perfil de Krumhansl-Schmuckler
croma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
maior = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
menor = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
notas = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
melhor = max(((np.corrcoef(np.roll(perfil, i), croma)[0,1], notas[i], modo)
              for perfil, modo in [(maior,"maior"),(menor,"menor")] for i in range(12)))
print(f"Tom provável: {melhor[1]} {melhor[2]} (confiança {melhor[0]:.2f})")
```

Confira o BPM em dobro/metade: detector confunde 75↔150 e 70↔140 o tempo todo. Se o gênero alvo pede 150 e a medição deu 75, provavelmente é a mesma grade. Valide ouvindo o clique sobre a faixa ou contando batidas em 15 s.

Estrutura: marque onde entra voz, refrão e breaks (novidade espectral do librosa ou inspeção do waveform). O remix se monta sobre essas seções.

### 2. Separar a voz (stem)

```bash
demucs --two-stems=vocals -o trabalho/stems musica.wav
# saída: trabalho/stems/htdemucs/musica/vocals.wav e no_vocals.wav
```

Use `htdemucs_ft` para qualidade máxima quando o tempo permitir. Vazamento de instrumental na voz é normal em refrão cheio — highpass em 100 Hz e gate suave limpam o resíduo grave.

### 3. Definir a grade do remix

| Gênero | BPM alvo | Assinatura |
|---|---|---|
| Funk mandelão | 130–150 | tamborzão, grave contínuo, vocal chop, sirene/efeito |
| Phonk | 130–145 (drift) / 90–110 (classic) | cowbell no tom, 808 distorcido, sample lo-fi, Memphis vocal |
| Trap | 130–150 (half-time ~70) | hi-hat rolando (rolls 1/32), 808 longo afinado, piano dark |
| House | 122–128 | four-on-the-floor, offbeat de baixo/hat, piano stab |
| Lofi | 70–90 | swing, vinil, bateria empoeirada, acordes jazzy |
| Slowed+reverb | 0,75–0,85x do original | pitch cai junto, reverb grande, grave reforçado |

Se o BPM original estiver longe do alvo (>±8%), time-stretch da voz degrada: prefira escolher trechos (refrão) e re-pitch com formante preservado (`rubberband` ou librosa `effects.time_stretch`/`pitch_shift`), ou mude o alvo para perto do original e avise o usuário.

### 4. Construir a harmonia no tom

Progressões que funcionam sobre a maioria das melodias (graus do tom medido):
- Menor: i–VI–III–VII (pop), i–iv–VI–V (tensão), i–VII–VI–VII (phonk/trap dark).
- Maior: I–V–vi–IV, vi–IV–I–V.

Baixo/808 segue a fundamental de cada acorde, **afinado**: 808 é nota, não só grave. Piano/teclas tocam a tríade ou arpejo no tom. Sintetize os instrumentos com numpy (senoide + envelope para 808; Karplus-Strong ou amostras do usuário para piano) ou use samples que o usuário fornecer — não baixe pack comercial sem licença.

```python
# 808 afinado: senoide com pitch caindo no ataque + decaimento
import numpy as np
def oitocentos(freq, dur=0.9, sr=48000):
    t = np.arange(int(sr*dur))/sr
    f = freq * (1 + 1.5*np.exp(-t*60))            # "punch" de pitch no ataque
    onda = np.sin(2*np.pi*np.cumsum(f)/sr)
    return onda * np.exp(-t*4) * 0.9
# Lá menor: A1=55 Hz, F1=43.65, C2=65.41, G1=49
```

### 5. Montar a estrutura: intro → subida → drop

Arranjo padrão de remix para redes (60–90 s) e versão completa (2–3 min) seguem a mesma lógica:

1. **Intro** (4–8 compassos): só voz filtrada (lowpass abrindo) ou piano no tom; sem bateria ou só hat.
2. **Subida** (4 compassos): riser, snare roll acelerando, filtro abrindo, silêncio de 1 batida antes do drop.
3. **Drop** (8–16 compassos): bateria completa + 808 + voz no refrão.
4. **Break** (4–8): tira a bateria, voz + piano — respiro.
5. **Drop 2 / final**: volta com variação (vocal chop, cowbell, virada), termina em corte seco ou fade de 2 compassos.

Monte por compassos na grade: duração do compasso = 240/BPM segundos. Quantize todo corte de voz na grade (corte fora da grade = sensação de erro).

```python
# esqueleto de montagem por compassos (numpy)
sr = 48000; bpm = 140; compasso = 240/bpm
def colocar(buffer, audio, compasso_inicio, ganho=1.0):
    ini = int(compasso_inicio * compasso * sr)
    fim = min(len(buffer), ini + len(audio))
    buffer[ini:fim] += audio[:fim-ini] * ganho
```

### 6. Slowed+reverb (quando é o pedido)

```bash
# 0.8x com pitch caindo junto (resample) + reverb
ffmpeg -y -i musica.wav -af "aresample=48000,asetrate=48000*0.8,aresample=48000,\
aecho=0.8:0.9:120|180:0.35|0.25,bass=g=4:f=90" slowed.wav
```
Reverb melhor: convolução com IR de sala (`afir`) se houver arquivo de impulso; `aecho` é aproximação aceitável para redes.

### 7. Mix e master

- Voz na frente: -3 a -6 dB acima do beat no drop; de-esser leve se o stem chiou.
- 808 e kick disputando grave: sidechain curto do kick no 808 ou kick sem cauda grave.
- Limiter no master, loudness -14 LUFS para redes (-9 a -11 se for "versão loud" pedida, avisando a distorção).
- Confira em mono: cowbell/piano muito abertos somem no celular.

### 8. Vídeo cortado na batida (se pedido)

Use a grade de batidas do remix final (não do original): cortes nos tempos fortes (início de compasso e drop), punch-in nas batidas de destaque, flash/zoom no drop.

```python
batidas = [inicio + i*(60/bpm) for i in range(int(duracao*bpm/60))]
# cortes de clipe nos compassos: batidas[::4]
```

Monte com ffmpeg `trim`/`concat` por trecho (ver skill `corte-automatico` para o padrão de EDL) e mux com o áudio do remix. Confira sincronia extraindo frames nos 3 primeiros cortes do drop.

### 9. Entregáveis

- `remix.wav` (48 kHz/24-bit) e `remix.mp3` (320 kbps).
- Stems: `voz.wav`, `beat.wav` (instrumental do remix), e o `no_vocals` original se separado.
- Vídeo, se pedido.
- Ficha curta: BPM/tom medidos, gênero, BPM final, estrutura em compassos.

## QC

- [ ] Beat no tempo com a voz do início ao fim (ouvir intro, drop e final — deriva denuncia BPM errado).
- [ ] 808/piano no tom (sem nota "briga" com a melodia).
- [ ] Voz inteligível sobre o drop; sem artefato metálico de stretch.
- [ ] LUFS/true peak conferidos; mono ok.
- [ ] Cortes de vídeo nas batidas (frames conferidos).
- [ ] Aviso de direitos dado uma vez, sem bloquear o trabalho.

## Armadilhas

- **BPM metade/dobro**: o erro nº 1. Valide antes de construir qualquer coisa.
- **Tom pelo cromagrama** erra em música com modulação ou muito percussiva: confirme tocando a fundamental sobre o refrão.
- **Stretch >8%** destrói a voz; troque o alvo ou use só trechos.
- **808 desafinado** soa como erro mesmo para leigo; afine sempre.
- **Demucs em CPU** demora; não prometa "rapidinho" em faixa de 4 min.
- **Drop sem silêncio antes**: 1 batida de vazio faz o drop parecer o dobro de grande.
- **Master estourado**: loudness alta sem limiter vira distorção no upload (a plataforma normaliza para -14 de qualquer jeito).

## Referências

- `references/generos.md` — receita detalhada por gênero (padrões de bateria, elementos, BPM).
- `references/bateria-sintetizada.md` — sintetizar kick/snare/hat/cowbell com numpy/ffmpeg.
