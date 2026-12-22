# Bateria sintetizada (numpy)

```python
import numpy as np
SR = 48000
def kick(dur=0.35):
    t = np.arange(int(SR*dur))/SR
    f = 45 + 120*np.exp(-t*45)                       # pitch 165→45 Hz
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*9)
def snare(dur=0.22):
    t = np.arange(int(SR*dur))/SR
    ruido = np.random.randn(len(t)) * np.exp(-t*22)
    corpo = np.sin(2*np.pi*190*t) * np.exp(-t*30)
    return ruido*0.7 + corpo*0.5
def hat(dur=0.05, aberto=False):
    d = 0.3 if aberto else dur
    t = np.arange(int(SR*d))/SR
    ruido = np.random.randn(len(t))
    ruido = np.diff(np.append(0, ruido))             # highpass tosco
    return ruido * np.exp(-t*(8 if aberto else 90)) * 0.5
def cowbell(freq=587.33, dur=0.4):                    # ré5; afine no tom da música
    t = np.arange(int(SR*dur))/SR
    onda = np.sign(np.sin(2*np.pi*freq*t)) + np.sign(np.sin(2*np.pi*freq*1.48*t))
    return onda * np.exp(-t*9) * 0.22
def clap(dur=0.3):
    t = np.arange(int(SR*dur))/SR
    ruido = np.random.randn(len(t))
    env = np.exp(-t*14) * (1 + 0.8*np.exp(-((t-0.02)**2)/0.00005))
    return ruido * env * 0.4

# sequenciador de 16 passos
def sequencia(bpm, padroes, compassos=4):
    passo = 60/bpm/4
    buf = np.zeros(int(SR*passo*16*compassos))
    sons = {"kick": kick(), "snare": snare(), "hat": hat(), "hat_aberto": hat(aberto=True),
            "cowbell": cowbell(), "clap": clap()}
    for nome, passos in padroes.items():
        som = sons[nome]
        for c in range(compassos):
            for p in passos:
                ini = int((c*16+p)*passo*SR)
                fim = min(len(buf), ini+len(som))
                buf[ini:fim] += som[:fim-ini]
    return buf
# house: sequencia(124, {"kick":[0,4,8,12], "hat_aberto":[2,6,10,14], "clap":[4,12]})
```

Notas:
- Normalize o buffer antes de salvar (pico ≤ -1 dBFS) e some com voz/808 em float.
- Cowbell fora do tom denuncia o remix; ajuste `freq` para uma nota da escala.
- Para piano, prefira samples do usuário; síntese Karplus-Strong serve para pluck:
  ruído curto realimentado com atraso de `SR/freq` amostras e lowpass no loop.
