# Receitas — Corte Automático

## Detectar silêncios
```bash
ffmpeg -i audio.wav -af silencedetect=noise=-38dB:d=0.25 -f null - 2>&1 | grep silence_
# calibrar limiar: medir o ruído de fundo
ffmpeg -i audio.wav -af astats=metadata=1:reset=1 -f null - 2>&1 | grep -i "RMS level"
```

## Remoção automática simples (só silêncio, sem EDL)
Útil para rascunho rápido; para entrega, prefira o EDL por palavra.
```bash
ffmpeg -i bruto.mp4 -af "silenceremove=start_periods=1:start_threshold=-38dB:start_silence=0.2:stop_periods=-1:stop_threshold=-38dB:stop_silence=0.25" -c:v libx264 -crf 18 saida.mp4
```
Atenção: `silenceremove` só mexe no áudio — vídeo e áudio dessincronizam. Use apenas em material só de áudio, ou gere os tempos e aplique o mesmo corte no vídeo via EDL.

## Medir loudness
```bash
ffmpeg -i saida.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
```

## Zoom punch-in num trecho
```bash
ffmpeg -i entrada.mp4 -vf "crop=iw/1.12:ih/1.12:(iw-iw/1.12)/2:(ih-ih/1.12)/3,scale=1080:1920:flags=lanczos" -c:a copy saida.mp4
```

## Queimar legenda .ass / embutir .srt
```bash
ffmpeg -i saida.mp4 -vf "ass=legenda.ass" -c:a copy com-legenda.mp4
ffmpeg -i saida.mp4 -i legenda.srt -c copy -c:s mov_text com-srt.mp4
```

## Extrair frame para conferir enquadramento
```bash
ffmpeg -y -ss 00:00:05 -i saida.mp4 -frames:v 1 frame.png
```

## Juntar muitos segmentos (demuxer concat)
```bash
printf "file 'seg000.mp4'\nfile 'seg001.mp4'\n" > lista.txt
ffmpeg -f concat -safe 0 -i lista.txt -c copy junto.mp4   # só se todos tiverem mesmos codecs/parâmetros
```
