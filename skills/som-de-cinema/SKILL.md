---
name: som-de-cinema
description: Desenha o som de um vídeo sincronizando efeitos sonoros (whoosh, impacto, pop, shutter, riser, trovão, clique, papel, moeda) aos cortes e eventos da imagem, com ducking da música sob a voz e loudness final padronizada. Use quando o usuário pedir "coloca efeito sonoro", "sound design", "som de cinema", "whoosh nas transições", "impacto no corte", "deixa o áudio profissional", ou mandar vídeo mudo/sem graça para sonorizar.
---

# Som de Cinema

Efeito sonoro bom é o que o espectador sente e não nota: entra no frame exato do evento, no volume certo, e some. Esta skill detecta os eventos, escolhe o SFX certo para cada um, sincroniza ao frame e entrega a mix com ducking e loudness de plataforma.

## Entradas

- Vídeo já editado (imagem final — sonorizar antes do corte final é retrabalho).
- Biblioteca de SFX do usuário (pasta de wav/mp3) ou permissão para gerar/sintetizar efeitos simples. **Não baixe SFX de biblioteca comercial sem licença**; se não houver biblioteca, sintetize os básicos (receitas em `references/sfx-sintetizados.md`) ou peça os arquivos.
- Intensidade desejada: discreta (documentário/depoimento), padrão (Reels/YouTube), exagerada (meme/anúncio). Padrão se não disser.

## Mapa evento → SFX

| Evento na imagem | SFX | Sincronia |
|---|---|---|
| Transição rápida / whip / slide | whoosh (curto, 0,2–0,4 s) | pico do whoosh no frame do corte |
| Zoom punch-in | whoosh grave curto ou "fwoop" | início no corte |
| Texto/card aparece | pop / blip | ataque no 1º frame do texto |
| Foto/print na tela | shutter (clique de câmera) | no frame em que a foto "congela" |
| Número/preço revelado | impacto suave + shimmer | impacto no frame da revelação |
| Corte seco dramático | impacto/boom sub | ataque no corte, cauda livre |
| Antes de revelação | riser (subida 0,8–2 s) | termina exatamente na revelação |
| Céu/tempestade/virada sombria | trovão distante | após o flash/corte, com atraso natural |
| Lista/checklist | clique ou tick por item | um por item, pitch subindo levemente |
| Dinheiro/venda | caixa registradora / moedas | no evento, sem repetir em todo corte |
| Erro/negativa | buzz curto / record scratch (meme) | no frame do erro |
| Papel/documento | papel mexendo / carimbo | no movimento |
| Notificação/mensagem | ding de celular | na aparição da notificação |

Regra de ouro: **no máximo 1 SFX "grande" a cada ~3 s** e nem todo corte merece som. Corte sem evento visual = sem SFX.

## Workflow

### 1. Detectar cortes e eventos

```bash
# cortes
ffmpeg -i video.mp4 -vf "select='gt(scene,0.35)',showinfo" -f null - 2>&1 \
  | grep showinfo | sed -E 's/.*pts_time:([0-9.]+).*/\1/' > trabalho/cortes.txt
# folha de contato para classificar os eventos visualmente
ffmpeg -y -i video.mp4 -vf "fps=2,scale=320:-1,tile=8x8" trabalho/folha.png
```

Combine: tempos de corte + transcrição (Whisper, se houver fala — palavras-gatilho como número, "olha isso", nome do produto marcam revelação) + inspeção dos frames. Monte a **cue sheet**: `tempo | evento | SFX | ganho dB`. Mostre ao usuário antes de mixar se forem muitos cues (>15) ou intensidade exagerada.

### 2. Preparar os SFX

Padronize: 48 kHz, mono ou estéreo conforme o destino, trim do silêncio inicial (ataque no sample 0 — sincronia depende disso), fade-out curto se a cauda for cortada.

```bash
ffmpeg -y -i whoosh-bruto.wav -af "silenceremove=start_periods=1:start_threshold=-45dB,aresample=48000" sfx/whoosh.wav
```

Meça o pico de cada SFX para nivelar a biblioteca (picos entre -12 e -6 dBFS antes da mix; o ajuste fino é por cue).

### 3. Montar a trilha de SFX sincronizada

Cada cue entra com `adelay` no tempo exato. O **ataque** do efeito (não o início do arquivo) deve cair no evento: whoosh tem subida — antecipe o arquivo para o pico coincidir com o corte (tipicamente 60–120 ms antes).

```bash
ffmpeg -y -i video.mp4 \
  -i sfx/whoosh.wav -i sfx/pop.wav -i sfx/impacto.wav \
  -filter_complex "\
[1:a]adelay=4820|4820,volume=-14dB[s1]; \
[2:a]adelay=9100|9100,volume=-16dB[s2]; \
[3:a]adelay=12400|12400,volume=-10dB[s3]; \
[0:a][s1][s2][s3]amix=inputs=4:duration=first:normalize=0[mix]" \
  -map 0:v -map "[mix]" -c:v copy -c:a aac -b:a 192k trabalho/com-sfx.mp4
```

Para muitos cues, gere a trilha de SFX separada em Python (numpy/soundfile somando os arquivos num buffer estéreo) — mais fácil de ajustar e conferir:

```python
import soundfile as sf, numpy as np
sr = 48000; dur = 60.0
trilha = np.zeros((int(sr*dur), 2), dtype=np.float32)
def cue(arquivo, tempo, ganho_db, antecipar=0.0):
    audio, s = sf.read(arquivo, always_2d=True)
    assert s == sr
    ini = int((tempo - antecipar) * sr)
    fim = min(len(trilha), ini + len(audio))
    trilha[ini:fim] += audio[:fim-ini] * (10 ** (ganho_db/20))
cue("sfx/whoosh.wav", 4.94, -14, antecipar=0.12)  # pico no corte de 4,94 s
cue("sfx/pop.wav", 9.10, -16)
sf.write("trabalho/sfx.wav", trilha, sr)
```

### 4. Ducking: música abaixa sob a voz

Se houver música + voz, ducking por sidechain — a voz comanda o compressor da música:

```bash
ffmpeg -y -i voz.wav -i musica.wav -filter_complex "\
[1:a][0:a]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=300[musica-duck]; \
[0:a][musica-duck]amix=inputs=2:duration=first:normalize=0[mix]" \
  -map "[mix]" mix.wav
```

Alvo: música 18–25 dB abaixo da voz durante a fala, subindo nas pausas e no clímax. Se o ducking "respirar" (bombear), aumente o release para 400–600 ms e reduza o ratio.

### 5. Níveis de referência por tipo de SFX (relativos à voz)

| SFX | Ganho típico |
|---|---|
| Whoosh de transição | -18 a -12 dB |
| Pop/blip de texto | -20 a -14 dB |
| Shutter | -18 a -12 dB |
| Impacto/boom | -12 a -6 dB (é o evento) |
| Riser | começa -24 dB, termina -12 dB |
| Trovão | -16 a -10 dB, grave presente mas sem estourar |
| Clique/tick | -22 a -16 dB |

Em celular (alto-falante pequeno), grave some: impacto precisa de harmônico médio (200–500 Hz) para ser percebido. Confira a mix num fone e, se possível, simulando mono.

### 6. Loudness final e entrega

```bash
ffmpeg -y -i trabalho/com-sfx.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11" \
  -c:v copy -c:a aac -b:a 192k saida.mp4
ffmpeg -i saida.mp4 -af loudnorm=print_format=json -f null -   # conferir
```

Entregáveis: vídeo final, cue sheet (tempo/evento/SFX/ganho), trilha de SFX separada (wav) se o usuário for remontar.

## QC

- [ ] Cada SFX cai no frame do evento (conferir 3 cues com frame extraído no tempo do cue).
- [ ] Nenhum SFX cobre palavra importante (ouvir com atenção nos cues sobre fala).
- [ ] Sem clipping: true peak ≤ -1 dBTP; LUFS -14 ±1.
- [ ] Ducking sem bombeamento audível.
- [ ] Mono não cancela efeito (whoosh estéreo fora de fase some no celular).
- [ ] Intensidade coerente com o pedido (discreta/padrão/exagerada).

## Armadilhas

- **Whoosh em todo corte** vira ruído e cansa em 15 s. Só em transição com movimento.
- **Sincronia pelo início do arquivo**: arquivo com 200 ms de silêncio inicial atrasa tudo. Trim sempre.
- **Impacto sem headroom**: boom + voz + música somam e clipam; deixe o limitador/loudnorm por último e confira o true peak.
- **SFX de biblioteca com marca d'água** ou sem licença: não usar em entrega comercial.
- **Riser que termina depois da revelação** mata o efeito; o fim do riser É a revelação.
- **Reverb incompatível**: SFX seco demais em cena com eco (ou vice-versa) soa colado; um toque de `aecho` curto ou reverb leve aproxima os espaços.

## Referências

- `references/sfx-sintetizados.md` — gerar whoosh/pop/impacto/riser/clique com ffmpeg/Python quando não há biblioteca.
- `references/cue-sheet-modelo.md` — modelo de cue sheet e checklist de mix.
