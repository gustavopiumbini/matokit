# TESTES — o que foi validado e onde

Última rodada: 2026-12-22, ambiente Linux com ffmpeg/ffprobe, Python 3
(numpy + Pillow) e Node. **Sem Chrome/Chromium e sem Blender** neste ambiente.

## Testado e aprovado ✅

### Assets gerados (`assets/extras/`, `assets/sfx/`)
- **54 WAV** validados (abrem, frames > 0, 44,1/48 kHz): 24 SFX sintetizados,
  24 peças de drum kit (48 kHz mono, incl. 808 em 10 notas) e 6 music beds.
- **6 music beds**: exatamente 8,00 s, estéreo, 48 kHz (pad lofi, trap dark
  140 BPM, house 124 BPM, phonk cowbell 135 BPM, corporativo leve 100 BPM,
  drone de tensão).
- **8 overlays PNG**: 1080×1920 RGBA (grão, vinheta, vazamento de luz
  quente/frio, poeira, scanlines, safe-zone 9:16, flash branco).
- **16 LUTs `.cube`**: `LUT_3D_SIZE 33`, 35.937 linhas de dados cada,
  valores em [0,1]; aplicadas de verdade via `lut3d` do ffmpeg no vídeo de
  teste abaixo.

### Scripts
- `py_compile` OK nos 8 scripts de `scripts/` + `templates/blender_produto.py`.
- `--help` OK nos 8 scripts.
- `fetch_cc0_assets.py --list` e `--dry-run` (Poly Haven + Kenney) OK sem
  rede; o download em si não foi executado (opcional, roda só manualmente).
- `video_probe.py` e `extract_frames.py --count 4 --sheet` rodaram sobre o
  vídeo de teste (probe correto; 4 frames + contact sheet gerados).
- `bash -n install.sh` OK.

### Instalador
- `CLAUDE_SKILLS_DIR=<tmp> bash install.sh`: instalou as **12 skills** no
  destino temporário, exit 0, e reportou corretamente o que falta aqui
  (Chrome ausente; Blender opcional ausente) sem abortar.

### Vídeo de teste ponta a ponta (ffmpeg)
Montado um vídeo sintético 9:16 de 6 s: gradiente animado + LUT
`teal-orange.cube` (`lut3d`) + overlay `vinheta.png` + music bed house +
SFX `boom.wav` deslocado 1,2 s (`adelay`) + `loudnorm I=-14`.
Verificação com ffprobe/loudnorm:
- h264 1080×1920 @ 30 fps, AAC estéreo, duração 6,000 s;
- loudness medido **−14,63 LUFS** (single-pass; para cravar −14 use
  loudnorm em 2 passes, como manda a skill `exportacao-e-entrega`);
- observação: `loudnorm` sobe o áudio para 96 kHz — finalize com
  `aresample=48000` (testado: AAC 48 kHz OK).

## Não testado aqui ⚠️ (precisa da sua máquina)
- **Templates HTML + render quadro a quadro no Chrome**
  (`templates/particle_film.html`, `templates/motion_reel.html`,
  `scripts/render_html_frames.py`): sem Chrome/Playwright neste ambiente.
  Rode um vídeo curto de cada skill (`filme-epico`, `reels-motion`) e
  confira os frames de aprovação antes de render longo.
- **Blender** (`templates/blender_produto.py`, skill `produto-3d`): só
  compilação sintática. Em Blender < 4.2 o nome do engine EEVEE pode
  precisar de ajuste (`BLENDER_EEVEE_NEXT`).
- **Whisper/Demucs/librosa** (corte automático, remix, BPM/tom): dependem de
  pacotes/modelos baixados na primeira execução; `bpm_key.py` sem librosa
  avisa como instalar e sai com código 0.
- **Downloads CC0 reais** (`fetch_cc0_assets.py` sem `--dry-run`): URLs e
  licenças devem ser conferidas na fonte no dia do download.
- **Windows** (`install.ps1`): não executado aqui; revise caminhos do
  Chrome/Blender na sua máquina.

## Como repetir
```bash
python3 -m py_compile scripts/*.py templates/blender_produto.py
python3 scripts/fetch_cc0_assets.py --list
CLAUDE_SKILLS_DIR=/tmp/skills-teste bash install.sh
ffmpeg -i seu-video.mp4 -vf lut3d=assets/extras/luts/teal-orange.cube -c:a copy teste-lut.mp4
```

## Rodada 2 — sons, materiais, extras e skills novas (2026-12-22)
- Biblioteca SFX: 350 WAV 48kHz mono 16-bit em 14 categorias validados (hashes únicos, catálogo JSON/CSV confere com disco, nenhum silencioso).
- Materiais: 54 materiais PBR, 162 PNG 512x512 validados com PIL, tileabilidade medida; script Blender só sintaxe (sem Blender aqui).
- Extras: 16 LUTs .cube, drum kit, 6 music beds de 8s, 8 overlays 1080x1920 validados.
- Skills novas (beat-edit, modo-campanha, formato-yap): check_env, qc_video e qc_captions testados com casos bons e ruins.
- Não testado aqui: render HTML/Chrome, Blender, Whisper/Demucs/librosa, download CC0 real, install.ps1 no Windows.
