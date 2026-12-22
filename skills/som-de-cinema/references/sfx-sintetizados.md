# SFX sintetizados (sem biblioteca)

Gerados com ruído filtrado e senoides — servem para whoosh, pop, impacto, riser e clique convincentes o bastante para redes sociais.

## Whoosh (ruído com filtro varrendo)
```bash
ffmpeg -y -f lavfi -i "anoisesrc=d=0.45:c=pink:a=0.8" \
  -af "bandpass=f='400+2600*sin(PI*t/0.45)':width_type=o:width=1.2,afade=t=in:d=0.18,afade=t=out:st=0.27:d=0.18,volume=-6dB" \
  sfx/whoosh.wav
```

## Pop / blip (senoide com pitch caindo)
```bash
ffmpeg -y -f lavfi -i "sine=frequency=700:d=0.12" \
  -af "aeval='val(0)*exp(-40*t)':c=same,afade=t=out:st=0.08:d=0.04" sfx/pop.wav
# variante em Python (pitch 900→300 Hz) soa mais "bolha"
```

## Impacto / boom (sub com decaimento + clique inicial)
```bash
ffmpeg -y -f lavfi -i "sine=frequency=55:d=1.2" -f lavfi -i "anoisesrc=d=0.05:c=white:a=0.5" \
  -filter_complex "[0:a]aeval='val(0)*exp(-3.5*t)':c=same[sub];[1:a]highpass=f=800[click];[sub][click]amix=inputs=2:normalize=0" \
  sfx/impacto.wav
```

## Riser (ruído + tom subindo)
```python
import numpy as np, soundfile as sf
sr, dur = 48000, 1.5
t = np.arange(int(sr*dur))/sr
freq = 200 * (2 ** (2*t/dur))                    # sobe 2 oitavas
tom = np.sin(2*np.pi*np.cumsum(freq)/sr) * 0.25
ruido = np.random.randn(len(t)) * 0.08
env = (t/dur) ** 2                                # cresce até o fim
sf.write("sfx/riser.wav", (tom+ruido)*env, sr)
```

## Clique / tick
```bash
ffmpeg -y -f lavfi -i "anoisesrc=d=0.03:c=white:a=0.7" -af "highpass=f=2000,afade=t=out:st=0.01:d=0.02" sfx/clique.wav
```

## Shutter (dois cliques)
```bash
ffmpeg -y -f lavfi -i "anoisesrc=d=0.02:c=white:a=0.8" -f lavfi -i "anoisesrc=d=0.02:c=white:a=0.6" \
  -filter_complex "[0:a]highpass=f=1500[a];[1:a]highpass=f=1500,adelay=70|70[b];[a][b]amix=inputs=2:normalize=0" \
  sfx/shutter.wav
```

## Trovão (ruído grave com envelope lento)
```bash
ffmpeg -y -f lavfi -i "anoisesrc=d=3:c=brown:a=0.9" \
  -af "lowpass=f=220,afade=t=in:d=0.25,afade=t=out:st=1.2:d=1.8" sfx/trovao.wav
```
