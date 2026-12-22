# Receitas de medição — Clonar Estilo

## Cortes (mudança de cena)
```bash
ffmpeg -i ref.mp4 -vf "select='gt(scene,0.35)',showinfo" -f null - 2>&1 \
  | grep showinfo | sed -E 's/.*pts_time:([0-9.]+).*/\1/'
# talking-head/jump cut: baixar para 0.12 e validar com frames
ffmpeg -i ref.mp4 -vf "select='gt(scene,0.12)',showinfo" -f null - 2>&1 | grep -c showinfo
```

## Frames de amostragem
```bash
ffmpeg -y -i ref.mp4 -vf "fps=1/2,scale=360:-1,tile=6x4" folha.png   # folha de contato
```

## Cor: médias e contraste
```bash
ffmpeg -i frame.png -vf "signalstats,metadata=print" -f null - 2>&1 | grep -E "YAVG|UAVG|VAVG|YMIN|YMAX|SATAVG"
ffmpeg -i frame.png -vf scale=1:1 -f rawvideo -pix_fmt rgb24 - | xxd -p   # cor média RGB
```

## Loudness
```bash
ffmpeg -i ref.mp4 -af loudnorm=print_format=json -f null -
ffmpeg -i ref.mp4 -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
```

## BPM de trecho musical
```python
import librosa
y, sr = librosa.load("trecho.wav")
bpm, _ = librosa.beat.beat_track(y=y, sr=sr)
print(float(bpm))
```

## Aplicar punch-in alternado / zoom lento
```bash
# punch-in 1.12
-vf "crop=iw/1.12:ih/1.12:(iw-iw/1.12)/2:(ih-ih/1.12)/3,scale=1080:1920:flags=lanczos"
# zoom lento suave via crop animado (z de 1.00 a 1.08 em 4 s)
-vf "crop=w='iw/(1+0.02*t)':h='ih/(1+0.02*t)':x='(iw-ow)/2':y='(ih-oh)/3',scale=1080:1920"
```
