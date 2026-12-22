# Overlays PNG 1080×1920 com alpha

Grão, vinheta, vazamentos de luz quente/frio, poeira, scanlines, moldura de safe-zone e flash. Uso: `ffmpeg -i in.mp4 -i overlay.png -filter_complex "[0][1]overlay=0:0" out.mp4` (grão/poeira: varie a opacidade ou desloque por frame).
