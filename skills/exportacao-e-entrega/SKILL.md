---
name: exportacao-e-entrega
description: Exporta o vídeo final nos presets certos para Reels, TikTok, YouTube Shorts e YouTube, normaliza o áudio para -14 LUFS, gera a capa e roda um QC final (safe zones, legenda, loudness, primeiro frame). Use no fim de qualquer produção de vídeo, ou quando um arquivo foi recusado, ficou mudo/baixo ou borrado ao postar.
---

# Exportação e Entrega

Vídeo bom exportado errado parece vídeo ruim. Esta skill fecha a produção.

## Presets
| Destino | Resolução | FPS | Vídeo | Áudio |
|---|---|---|---|---|
| Reels / TikTok / Shorts | 1080×1920 (9:16) | 30 | H.264, CRF 18, preset slow | AAC 192 kbps, 48 kHz |
| YouTube longo | 1920×1080 (16:9) | 30 | H.264, CRF 18 | AAC 192 kbps, 48 kHz |
| Feed quadrado | 1080×1080 (1:1) | 30 | H.264, CRF 18 | AAC 192 kbps |
| Anúncio (Meta) | 1080×1920 ou 1080×1350 | 30 | H.264, CRF 19, ≤ 30 MB se possível | AAC 192 kbps |

Comando base (vertical):
```bash
ffmpeg -i master.mp4 \
  -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30" \
  -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart \
  exportados/video_reels.mp4
```

## Loudness: −14 LUFS
Plataformas normalizam para ≈ −14 LUFS. Entregue já nesse alvo para não
ser abaixado (nem ficar baixo demais):
```bash
# 1) medir
ffmpeg -i video.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
# 2) aplicar com os valores medidos (measured_*) em um segundo passe
```
Atalho de um passe (aceitável para conteúdo diário):
```bash
ffmpeg -i video.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:v copy video_norm.mp4
```
Pico verdadeiro (true peak) nunca acima de −1 dBTP.

## Capa
- Extraia o frame mais forte ou monte capa com título de 3–5 palavras
  (fonte e cores de `marca-e-estilo`), texto dentro da safe zone central
  (o grid corta as bordas do 9:16 para ~4:5/1:1).
- Entregue `capa.jpg` (1080×1920) ao lado do vídeo.

## QC final (checklist, sem pular)
- [ ] Primeiro frame já comunica (nada de tela preta ou fade lento)
- [ ] Legenda legível, sincronizada e fora das áreas cobertas pelo app
- [ ] Áudio em −14 LUFS, sem estouro, voz acima da trilha
- [ ] Nenhum texto cortado nas bordas; logo com respiro
- [ ] Duração e formato conforme o briefing; arquivo abre e toca até o fim
- [ ] Nome do arquivo com data/versão; master guardado separado do exportado

Confira com `scripts/video_probe.py` e frames de `scripts/extract_frames.py`.

## Entrega padrão
```
exportados/
├── 2026-12-22_reel-drop_reels.mp4
├── 2026-12-22_reel-drop_capa.jpg
└── legenda-do-post.txt   (legenda + comentário fixado + hashtags, se pedidas)
```
Resuma em 3 linhas: o que é, onde postar, horário sugerido (se houver dado
do perfil). Não invente horário "mágico" sem dado da conta.
