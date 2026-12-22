#!/usr/bin/env python3
"""Gera a biblioteca de sons do pack: 100% sintetizada por código.

Nenhum som é baixado ou copiado de terceiros — tudo nasce de osciladores,
ruído filtrado e envelopes, com seed determinística por arquivo. Por isso os
WAVs gerados seguem a licença do repositório (ver README da pasta).

Saída padrão: assets/sfx-library/ com 14 categorias, catalog.json e
catalog.csv (arquivo, categoria, duração, sync_point_s, uso_sugerido, nível).

Uso:
    python3 scripts/make_sfx_library.py
    python3 scripts/make_sfx_library.py --out /tmp/teste-sfx
    python3 scripts/make_sfx_library.py --only impactos,camera-e-foto

Requer numpy. scipy é usado se estiver presente (filtros melhores); sem ele,
cai para filtragem via FFT.
"""
import argparse
import csv
import hashlib
import json
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000  # 48 kHz, mono, 16-bit

try:
    from scipy import signal as _sig
    _HAVE_SCIPY = True
except Exception:  # pragma: no cover
    _HAVE_SCIPY = False


# ---------------------------------------------------------------- primitivas
def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def rng_for(name: str) -> np.random.Generator:
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)
    return np.random.default_rng(seed)


def env_decay(dur: float, decay: float = 4.0, attack: float = 0.002) -> np.ndarray:
    t = t_axis(dur)
    e = np.exp(-decay * t / max(dur, 1e-6))
    a = min(int(SR * attack), len(e))
    if a > 1:
        e[:a] *= np.linspace(0, 1, a)
    return e


def env_bell(dur: float, peak_at: float = 0.5, sharp: float = 2.0) -> np.ndarray:
    """Envelope suave que sobe e desce (whoosh, vento, onda)."""
    x = np.linspace(0, 1, int(SR * dur))
    e = np.exp(-sharp * ((x - peak_at) / 0.5) ** 2)
    e *= np.minimum(1, np.minimum(x, 1 - x) * 40)  # micro-fades nas pontas
    return e


def env_adsr(dur: float, attack=0.01, decay=0.1, sustain=0.6, release=0.2):
    n = int(SR * dur)
    e = np.ones(n) * sustain
    a, d, r = int(SR * attack), int(SR * decay), int(SR * release)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if d and a + d < n:
        e[a:a + d] = np.linspace(1, sustain, d)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def osc(f0: float, dur: float, f1: float | None = None, wave_: str = "sine",
        vibrato_hz: float = 0.0, vibrato_depth: float = 0.0) -> np.ndarray:
    t = t_axis(dur)
    if f1 is None:
        f1 = f0
    # glide exponencial (soa natural em pitch)
    freq = f0 * (max(f1, 1.0) / f0) ** (t / max(dur, 1e-6))
    if vibrato_hz:
        freq = freq * (1 + vibrato_depth * np.sin(2 * np.pi * vibrato_hz * t))
    phase = 2 * np.pi * np.cumsum(freq) / SR
    if wave_ == "sine":
        return np.sin(phase)
    if wave_ == "tri":
        return 2 * np.abs(2 * (phase / (2 * np.pi) % 1) - 1) - 1
    if wave_ == "saw":
        return 2 * (phase / (2 * np.pi) % 1) - 1
    if wave_ == "square":
        return np.sign(np.sin(phase))
    raise ValueError(wave_)


def fm(carrier: float, dur: float, mod_ratio: float = 2.0, index: float = 3.0,
       f1: float | None = None, index_decay: float = 3.0) -> np.ndarray:
    t = t_axis(dur)
    base = carrier if f1 is None else carrier * (f1 / carrier) ** (t / dur)
    idx = index * np.exp(-index_decay * t / dur)
    phase = 2 * np.pi * np.cumsum(base) / SR
    mod = idx * np.sin(2 * np.pi * np.cumsum(base * mod_ratio) / SR)
    return np.sin(phase + mod)


def noise(rng, dur: float, color: str = "white") -> np.ndarray:
    n = int(SR * dur)
    x = rng.standard_normal(n)
    if color == "white":
        return x / 3.0
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    freqs[0] = 1.0
    power = {"pink": 0.5, "brown": 1.0, "blue": -0.5}[color]
    spec = spec / freqs ** power
    y = np.fft.irfft(spec, n)
    return y / (np.max(np.abs(y)) + 1e-9)


def filt(x: np.ndarray, kind: str, cutoff: float, q: float = 0.707) -> np.ndarray:
    cutoff = float(np.clip(cutoff, 20, SR / 2 - 100))
    if _HAVE_SCIPY and len(x) > 64:
        if kind == "bandpass":
            half_oct = 1.0 / max(q, 0.2)
            wn = [max(25.0, cutoff * 2 ** -half_oct),
                  min(SR / 2 - 200, cutoff * 2 ** half_oct)]
            sos = _sig.butter(2, wn, btype="bandpass", fs=SR, output="sos")
        else:
            sos = _sig.butter(2, cutoff, btype=kind, fs=SR, output="sos")
        return _sig.sosfilt(sos, x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    if kind == "lowpass":
        gain = 1 / np.sqrt(1 + (freqs / cutoff) ** 4)
    elif kind == "highpass":
        gain = 1 / np.sqrt(1 + (cutoff / np.maximum(freqs, 1)) ** 4)
    else:  # bandpass
        gain = np.exp(-0.5 * (np.log2(np.maximum(freqs, 1) / cutoff) * q) ** 2)
    return np.fft.irfft(spec * gain, len(x))


def sweep_noise(rng, dur: float, f0: float, f1: float, color="white",
                q: float = 1.4) -> np.ndarray:
    """Ruído com centro de banda varrendo f0->f1 (whoosh/riser)."""
    base = noise(rng, dur, color)
    steps = 8
    centers = np.exp(np.linspace(math.log(f0), math.log(f1), steps))
    x = np.linspace(0, 1, len(base))
    out = np.zeros_like(base)
    for i, c in enumerate(centers):
        w = np.exp(-((x - i / (steps - 1)) * (steps - 1)) ** 2)
        out += filt(base, "bandpass", c, q) * w
    peak = np.max(np.abs(out)) + 1e-9
    return out / peak


def partials(freq: float, dur: float, ratios, amps, decay=4.0) -> np.ndarray:
    """Soma de parciais (sino, metal, piano, moeda...)."""
    t = t_axis(dur)
    out = np.zeros(len(t))
    for r, a in zip(ratios, amps):
        out += a * np.sin(2 * np.pi * freq * r * t) * np.exp(-decay * r ** 0.5 * t / dur)
    return out


def pluck(freq: float, dur: float, rng, damp: float = 0.996) -> np.ndarray:
    """Karplus-Strong: corda dedilhada."""
    n = int(SR * dur)
    period = max(2, int(SR / freq))
    buf = rng.standard_normal(period)
    out = np.zeros(n)
    idx = 0
    for i in range(n):
        cur = buf[idx]
        nxt = buf[(idx + 1) % period]
        val = damp * 0.5 * (cur + nxt)
        buf[idx] = val
        out[i] = cur
        idx = (idx + 1) % period
    return out


def reverb_tail(x: np.ndarray, seconds: float, rng, decay: float = 3.0) -> np.ndarray:
    """Cauda difusa sintética (convolução com ruído exponencial)."""
    n = int(SR * seconds)
    ir = rng.standard_normal(n) * np.exp(-decay * np.arange(n) / n)
    ir = filt(ir, "lowpass", 3500)
    wet = np.convolve(x, ir)[:len(x) + n // 2]
    dry = np.zeros(len(wet))
    dry[:len(x)] = x
    return dry + 0.35 * wet / (np.max(np.abs(wet)) + 1e-9)


def place(canvas: np.ndarray, sig: np.ndarray, at_s: float, gain: float = 1.0):
    start = int(SR * at_s)
    if start < 0:
        sig = sig[-start:]
        start = 0
    end = min(len(canvas), start + len(sig))
    if end > start:
        canvas[start:end] += gain * sig[:end - start]
    return canvas


def seq(parts, gap: float = 0.0) -> np.ndarray:
    """Concatena trechos com respiro entre eles."""
    out = []
    for p in parts:
        out.append(p)
        if gap:
            out.append(np.zeros(int(SR * gap)))
    return np.concatenate(out) if out else np.zeros(1)


def finalize(x: np.ndarray, peak_db: float = -1.0) -> tuple[np.ndarray, float]:
    x = np.asarray(x, dtype=np.float64)
    x = x - np.mean(x)
    # micro-fades de 3 ms: sem clique nas pontas
    f = min(int(SR * 0.003), len(x) // 2)
    if f > 1:
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
    peak = np.max(np.abs(x)) + 1e-12
    target = 10 ** (peak_db / 20)
    return x / peak * target, peak_db


def sync_of(x: np.ndarray) -> float:
    """Instante do maior pico de energia (janela de 5 ms)."""
    win = max(1, int(SR * 0.005))
    energy = np.convolve(x ** 2, np.ones(win), mode="same")
    return round(float(np.argmax(energy)) / SR, 3)


# ------------------------------------------------------------------- receitas
# Cada receita devolve (nome, sinal, sync_s|None, uso, peak_db)
def cat_whoosh():
    out = []
    specs = [
        ("whoosh-rapido", 0.35, 400, 3500, 0.55), ("whoosh-medio", 0.6, 300, 2800, 0.55),
        ("whoosh-lento", 1.1, 250, 2000, 0.5), ("whoosh-reverso", 0.6, 3200, 350, 0.35),
        ("whoosh-grave", 0.7, 150, 900, 0.55), ("whoosh-agudo", 0.45, 900, 6000, 0.55),
        ("whoosh-vento", 1.4, 200, 1200, 0.5), ("swoosh-curto", 0.22, 600, 4000, 0.5),
        ("swoosh-duplo", 0.8, 350, 3000, 0.35), ("chicote-ar", 0.3, 500, 5000, 0.7),
        ("whoosh-subida", 0.9, 300, 4500, 0.8), ("whoosh-descida", 0.9, 4500, 300, 0.25),
        ("passagem-camera", 0.5, 500, 2500, 0.5), ("whoosh-metalico", 0.55, 1200, 5000, 0.55),
        ("whoosh-suave", 0.8, 300, 1500, 0.5), ("whoosh-forte", 0.65, 200, 3800, 0.6),
        ("whoosh-longo-cinema", 1.8, 180, 2200, 0.55), ("swoosh-papel", 0.4, 1500, 7000, 0.5),
        ("whoosh-agua", 0.9, 400, 1800, 0.5), ("whoosh-fogo", 0.8, 250, 1600, 0.55),
        ("whoosh-orbita", 1.2, 300, 3200, 0.5), ("whoosh-zoom-in", 0.7, 400, 5500, 0.85),
        ("whoosh-zoom-out", 0.7, 5500, 400, 0.2), ("whoosh-triplo", 1.1, 350, 3000, 0.3),
        ("whoosh-final-suave", 1.0, 2800, 400, 0.3),
    ]
    for name, dur, f0, f1, peak in specs:
        rng = rng_for(name)
        x = sweep_noise(rng, dur, f0, f1) * env_bell(dur, peak, 1.6)
        if "duplo" in name or "triplo" in name:
            n = 2 if "duplo" in name else 3
            seg = sweep_noise(rng, dur / n, f0, f1) * env_bell(dur / n, 0.55, 1.8)
            x = seq([seg] * n)
        if "metalico" in name:
            x = x + 0.25 * partials(2400, dur, [1, 2.76, 5.4], [1, .5, .25], 6) * env_bell(dur, peak)
        out.append((name, x, round(dur * peak, 3), "transição entre cenas / movimento de câmera", -2.0))
    return out


def cat_impactos():
    out = []
    specs = [
        ("boom-grave", 55, 1.6), ("boom-medio", 75, 1.1), ("boom-curto", 90, 0.5),
        ("impacto-seco", 120, 0.35), ("soco", 100, 0.3), ("batida-porta", 85, 0.6),
        ("queda-pesada", 60, 0.9), ("tambor-grave", 70, 0.8), ("chute-bola", 110, 0.4),
        ("impacto-madeira", 180, 0.35), ("impacto-metal", 320, 0.9), ("impacto-vidro", 900, 0.5),
        ("estrondo", 45, 2.2), ("tapa", 400, 0.18), ("batida-caixa", 140, 0.45),
        ("impacto-terra", 50, 1.0), ("impacto-agua", 300, 0.6), ("impacto-gelo", 1200, 0.7),
        ("impacto-plastico", 500, 0.25), ("impacto-pedra", 220, 0.5),
        ("boom-duplo", 65, 1.4), ("impacto-reverso", 80, 0.9), ("soco-cartoon", 160, 0.35),
        ("batida-coracao-forte", 58, 0.7), ("impacto-final", 48, 2.6),
    ]
    for name, freq, dur in specs:
        rng = rng_for(name)
        sub = osc(freq, dur, freq * 0.45) * env_decay(dur, 3.2)
        burst = filt(noise(rng, min(dur, 0.25)), "lowpass", 900) * env_decay(min(dur, 0.25), 9)
        x = place(sub.copy(), burst, 0, 0.7)
        if "metal" in name or "vidro" in name or "gelo" in name:
            x = x + 0.5 * partials(freq * 3, dur, [1, 2.76, 5.43, 8.9], [1, .6, .35, .2], 5)
        if "madeira" in name or "caixa" in name or "pedra" in name:
            x = x + 0.6 * partials(freq * 2.2, dur, [1, 3.9, 7.1], [1, .4, .15], 9)
        if "agua" in name:
            x = x + 0.5 * sweep_noise(rng, dur, 1800, 500) * env_decay(dur, 4)
        if "duplo" in name or "coracao" in name:
            hit = osc(freq, 0.35, freq * 0.5) * env_decay(0.35, 4)
            x = seq([hit, hit * 0.8], gap=0.22)
        if "reverso" in name:
            x = x[::-1].copy()
        if "cartoon" in name:
            x = osc(300, dur, 60) * env_decay(dur, 3) + 0.3 * burst[:len(x)] if len(burst) >= len(x) else x
        sync = round(dur - 0.05, 3) if "reverso" in name else 0.01
        out.append((name, x, sync, "impacto / revelação / corte seco", -1.0))
    return out


def cat_risers():
    out = []
    specs = [
        ("riser-ruido-2s", 2.0, "noise-up"), ("riser-ruido-1s", 1.0, "noise-up"),
        ("riser-tom", 1.6, "tone-up"), ("riser-tensao", 3.0, "tension"),
        ("queda-tom", 1.2, "tone-down"), ("queda-ruido", 1.0, "noise-down"),
        ("riser-reverso-prato", 1.8, "cymbal-rev"), ("subida-alarme", 1.4, "alarm"),
        ("descida-alarme", 1.4, "alarm-down"), ("riser-sintetizador", 2.2, "synth"),
        ("queda-cartoon", 0.9, "cartoon-down"), ("subida-cartoon", 0.7, "cartoon-up"),
        ("riser-corda", 2.4, "strings"), ("riser-metalico", 1.8, "metal"),
        ("queda-vento", 1.6, "wind-down"), ("riser-vento", 2.0, "wind-up"),
        ("riser-pulso", 2.0, "pulse"), ("queda-digital", 0.8, "digital-down"),
        ("riser-digital", 1.2, "digital-up"), ("riser-sub-grave", 2.6, "sub"),
        ("queda-sub", 1.8, "sub-down"), ("riser-coro", 2.8, "choir"),
        ("riser-curto-impacto", 0.6, "noise-up"), ("queda-longa", 2.4, "tone-down"),
        ("riser-final-trailer", 3.2, "tension"),
    ]
    for name, dur, kind in specs:
        rng = rng_for(name)
        up = "down" not in kind and "queda" not in name
        swell = np.linspace(0.05, 1, int(SR * dur)) ** 1.6
        if kind in ("noise-up", "noise-down"):
            x = sweep_noise(rng, dur, 300 if up else 5000, 5000 if up else 300) * (swell if up else swell[::-1])
        elif kind in ("tone-up", "tone-down"):
            x = osc(220 if up else 1400, dur, 1400 if up else 180, "tri") * (swell if up else env_decay(dur, 1.2))
        elif kind == "tension":
            x = (osc(55, dur, 110, "saw") + osc(58, dur, 116, "saw")) * 0.4 * swell
            x += 0.4 * sweep_noise(rng, dur, 200, 3000) * swell
        elif kind == "cymbal-rev":
            x = filt(noise(rng, dur), "highpass", 6000) * swell
        elif kind in ("alarm", "alarm-down"):
            f = 600 if up else 1200
            x = osc(f, dur, f * (2 if up else 0.5), "square") * 0.35 * env_adsr(dur, 0.02, 0.05, 0.8, 0.15)
            x = filt(x, "lowpass", 3000)
        elif kind == "synth":
            x = sum(osc(110 * r, dur, 440 * r, "saw") for r in (1, 1.005, 2)) * 0.25 * swell
            x = filt(x, "lowpass", 2500)
        elif kind.startswith("cartoon"):
            x = osc(300 if up else 1200, dur, 1200 if up else 200) * env_adsr(dur, .01, .05, .9, .1)
            x += 0.2 * osc(600 if up else 2400, dur, 2400 if up else 400)
        elif kind == "strings":
            x = sum(osc(220 * r, dur, 440 * r, "saw", 5, 0.004) for r in (1, 1.5, 2)) * 0.22 * swell
            x = filt(x, "lowpass", 2800)
        elif kind == "metal":
            x = partials(800, dur, [1, 2.76, 5.43], [1, .5, .3], -1.5) * swell
        elif kind in ("wind-up", "wind-down"):
            x = filt(noise(rng, dur, "pink"), "bandpass", 700, 0.8) * (swell if up else swell[::-1])
        elif kind == "pulse":
            t = t_axis(dur)
            rate = 2 + 10 * t / dur
            gate = (np.sin(2 * np.pi * np.cumsum(rate) / SR) > 0).astype(float)
            x = osc(880, dur) * gate * swell * 0.7
        elif kind in ("digital-up", "digital-down"):
            steps = 16
            notes = np.exp(np.linspace(math.log(400), math.log(3200), steps))
            if not up:
                notes = notes[::-1]
            x = seq([osc(f, dur / steps, wave_="square") * 0.3 for f in notes])
        elif kind in ("sub", "sub-down"):
            x = osc(35 if up else 90, dur, 90 if up else 35) * (swell if up else env_decay(dur, 1.5))
        elif kind == "choir":
            x = sum(filt(osc(220 * r, dur, 330 * r, "saw", 4.5, 0.003), "bandpass", 900, 1.0)
                    for r in (1, 1.25, 1.5)) * 0.5 * swell
        else:
            x = sweep_noise(rng, dur, 300, 4000) * swell
        sync = round(dur - 0.03, 3) if up else 0.02
        out.append((name, x, sync, "subida de tensão antes da revelação" if up else "queda / alívio cômico", -3.0))
    return out


def _tone_seq(freqs, note=0.12, wave_="sine", decay=3.0, gap=0.0):
    return seq([osc(f, note, wave_=wave_) * env_decay(note, decay) for f in freqs], gap=gap)


def cat_ui():
    specs = [
        ("pop", [700], .09), ("pop-grave", [420], .1), ("pop-agudo", [1100], .08),
        ("clique-ui", [1800], .05), ("clique-suave", [900], .06), ("blip", [1200], .09),
        ("blip-duplo", [1000, 1400], .08), ("notificacao", [880, 1320], .14),
        ("notificacao-suave", [660, 990], .16), ("sucesso", [523, 659, 784], .13),
        ("sucesso-curto", [784, 1047], .11), ("erro", [220, 185], .16),
        ("erro-suave", [330, 262], .15), ("toggle-liga", [600, 900], .07),
        ("toggle-desliga", [900, 600], .07), ("ding", [1568], .5), ("ding-grave", [1047], .55),
        ("swipe-blip", [500, 1500], .12), ("voltar", [900, 600, 450], .08),
        ("avancar", [450, 600, 900], .08), ("alerta", [1047, 1047], .12),
        ("mensagem-enviada", [700, 1050, 1400], .09), ("mensagem-recebida", [1400, 1050], .1),
        ("carregando-fim", [523, 784, 1047], .12), ("confirmacao", [659, 880], .14),
    ]
    out = []
    for name, freqs, note in specs:
        rng = rng_for(name)
        if name.startswith("pop"):
            x = osc(freqs[0], note, freqs[0] * 0.4) * env_decay(note, 5)
        elif "clique" in name:
            x = filt(noise(rng, note), "bandpass", freqs[0], 2) * env_decay(note, 8)
            x += 0.4 * osc(freqs[0], note) * env_decay(note, 10)
        elif "ding" in name:
            x = partials(freqs[0], note, [1, 2.76, 5.4], [1, .4, .15], 4)
        elif "erro" in name:
            x = _tone_seq(freqs, note, "square", 2) * 0.4
            x = filt(x, "lowpass", 1800)
        elif "swipe" in name:
            x = osc(freqs[0], note, freqs[1]) * env_bell(note, 0.5)
        else:
            x = _tone_seq(freqs, note, "sine", 2.5)
            x += 0.25 * _tone_seq([f * 2 for f in freqs], note, "sine", 4)
        out.append((name, x, 0.01, "interface / notificação / confirmação", -4.0))
    return out


def _key_click(rng, dur=0.07, freq=2200, body=300):
    x = filt(noise(rng, dur), "bandpass", freq, 1.6) * env_decay(dur, 10)
    x += 0.7 * osc(body, dur, body * 0.7) * env_decay(dur, 12)
    return x


def cat_teclado():
    out = []
    singles = [
        ("tecla-mecanica", 2400, 320), ("tecla-suave", 1600, 260), ("tecla-grave", 1100, 200),
        ("tecla-aguda", 3200, 420), ("barra-espaco", 900, 160), ("enter", 1300, 240),
        ("backspace", 1800, 280), ("clique-mouse", 2600, 500), ("clique-mouse-solto", 2000, 380),
        ("clique-direito", 2200, 430), ("scroll-tick", 3400, 700), ("tecla-laptop", 2000, 300),
    ]
    for name, f, body in singles:
        rng = rng_for(name)
        x = _key_click(rng, 0.09, f, body)
        if "mouse" in name:
            x = seq([x, _key_click(rng, 0.07, f * 0.85, body) * 0.7], gap=0.045)
        out.append((name, x, 0.005, "digitação / clique em tela", -5.0))
    bursts = [
        ("digitacao-rapida", 14, 0.055), ("digitacao-lenta", 8, 0.16),
        ("digitacao-media", 11, 0.09), ("digitacao-frase", 18, 0.075),
        ("digitacao-com-enter", 10, 0.08), ("digitacao-com-espacos", 12, 0.085),
        ("cliques-seguidos", 6, 0.14), ("scroll-continuo", 20, 0.04),
        ("digitacao-mecanica-forte", 12, 0.07), ("digitacao-suave-longa", 16, 0.11),
        ("mouse-arrastar", 9, 0.06), ("teclas-aleatorias", 13, 0.065),
        ("digitacao-final-enter", 9, 0.08),
    ]
    for name, count, step in bursts:
        rng = rng_for(name)
        total = count * step + 0.15
        x = np.zeros(int(SR * total))
        at = 0.0
        for i in range(count):
            f = rng.uniform(1500, 3200)
            click = _key_click(rng, 0.07, f, rng.uniform(220, 420))
            if "espacos" in name and i % 4 == 3:
                click = _key_click(rng, 0.09, 900, 160)
            place(x, click * rng.uniform(0.7, 1.0), at)
            at += step * rng.uniform(0.75, 1.3)
        if "enter" in name:
            place(x, _key_click(rng, 0.1, 1300, 240) * 1.1, at + 0.05)
        out.append((name, x, 0.01, "digitação em tela / bastidor de computador", -5.0))
    return out


def cat_glitch():
    out = []
    specs = [
        ("glitch-curto", .35), ("glitch-longo", .9), ("glitch-voz-digital", .7),
        ("estatica-tv", .8), ("estatica-curta", .3), ("zap-laser", .28),
        ("zap-grave", .4), ("dados-chirp", .6), ("modem-sintetico", 1.4),
        ("erro-digital", .5), ("bitcrush-arp", .8), ("falha-sistema", 1.0),
        ("corte-digital", .22), ("repeticao-glitch", .8), ("ruido-branco-burst", .4),
        ("sinal-perdido", 1.2), ("interferencia", 1.0), ("scan-digital", .7),
        ("teleporte", .6), ("portal-digital", 1.1), ("glitch-metalico", .55),
        ("glitch-grave", .8), ("pixellacao", .65), ("buffering", 1.3), ("glitch-final", .45),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        if "estatica" in name or "ruido-branco" in name:
            x = filt(noise(rng, dur), "highpass", 1200) * env_adsr(dur, .01, .05, .85, .12)
        elif "zap" in name:
            x = osc(2400, dur, 300, "square") * env_decay(dur, 3) * 0.4
            x = filt(x, "lowpass", 5000)
        elif "chirp" in name or "scan" in name:
            freqs = rng.uniform(600, 3600, 14)
            x = seq([osc(f, dur / 14, f * rng.uniform(.6, 1.6), "square") * .3 for f in freqs])
        elif "modem" in name:
            parts = [osc(1200, .25, 800, "square") * .3,
                     seq([osc(f, .07, wave_="square") * .3 for f in rng.uniform(900, 2400, 8)]),
                     filt(noise(rng, .5), "bandpass", 1800, .7) * .6]
            x = seq(parts)
        elif "arp" in name:
            x = seq([osc(f, dur / 12, wave_="square") * .32 for f in
                     [440, 660, 880, 660, 990, 1320, 990, 660, 880, 1100, 880, 660]])
        elif "teleporte" in name or "portal" in name:
            x = fm(500, dur, 3.1, 6, 1800) * env_bell(dur, .55)
            x += .4 * sweep_noise(rng, dur, 400, 5000) * env_bell(dur, .6)
        elif "buffering" in name:
            tone = osc(740, .18) * env_adsr(.18, .01, .03, .8, .05)
            x = seq([tone, tone * .9, tone * .8], gap=.28)
        elif "interferencia" in name:
            t = t_axis(dur)
            x = (osc(120, dur, wave_="saw") * .25 + filt(noise(rng, dur), "bandpass", 2400, 2) * .5)
            x *= 0.6 + 0.4 * np.sin(2 * np.pi * 13 * t)
        else:  # glitch genérico: fatias repetidas de tom+ruído
            base = osc(rng.uniform(200, 700), dur, wave_="saw") * .35
            base += filt(noise(rng, dur), "bandpass", rng.uniform(900, 3000), 1.2) * .6
            slice_len = int(SR * rng.uniform(.02, .05))
            x = base.copy()
            pos = 0
            while pos < len(x):
                src = rng.integers(0, max(1, len(x) - slice_len))
                seg = base[src:src + slice_len] * rng.uniform(.4, 1.1)
                end = min(len(x), pos + slice_len)
                x[pos:end] = seg[:end - pos]
                if rng.random() < .25:
                    x[pos:end] = 0
                pos += slice_len
            x *= env_adsr(dur, .005, .05, .9, .08)
        out.append((name, x, 0.01, "glitch / tecnologia / corte digital", -3.0))
    return out


def cat_camera():
    out = []
    specs = [
        ("obturador-dslr", .28), ("obturador-suave", .22), ("obturador-celular", .18),
        ("obturador-rapido-duplo", .4), ("rajada-fotos", .9), ("flash-disparo", .5),
        ("flash-carregando", 1.2), ("foco-automatico", .35), ("foco-confirmado", .3),
        ("timer-foto", 1.5), ("avanco-filme", .7), ("rebobinar-filme", 1.1),
        ("zoom-lente", .8), ("zoom-lente-curto", .4), ("polaroid-ejetando", 1.3),
        ("polaroid-clique", .35), ("camera-antiga", .6), ("gravando-inicio", .4),
        ("gravando-fim", .4), ("beep-camera", .25), ("lente-trocando", .8),
        ("tripé-ajuste", .7), ("flash-estroboscopico", .9), ("obturador-longo", 1.4),
        ("foto-final-flash", .8),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        click = lambda f=3000, b=600: _key_click(rng, .06, f, b)
        if "rajada" in name:
            x = np.zeros(int(SR * dur))
            for i in range(6):
                place(x, click(), i * .13)
                place(x, click(2400, 450) * .7, i * .13 + .05)
        elif "flash-carregando" in name:
            x = osc(1800, dur, 5200) * np.linspace(.05, .5, int(SR * dur))
            x = filt(x, "highpass", 1500)
        elif "flash" in name or "foto-final" in name:
            x = np.zeros(int(SR * dur))
            place(x, filt(noise(rng, .12), "highpass", 5000) * env_decay(.12, 6), 0)
            place(x, osc(3200, .3, 2400) * env_decay(.3, 5) * .5, .02)
            if "estroboscopico" in name:
                for i in range(1, 4):
                    place(x, filt(noise(rng, .08), "highpass", 5000) * env_decay(.08, 7), i * .22)
        elif "foco-automatico" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 500, 1) * env_bell(dur, .5) * .8
            place(x, osc(1568, .12) * env_decay(.12, 3), dur - .14)
        elif "foco-confirmado" in name:
            x = _tone_seq([1568, 1568], .09, "sine", 3, gap=.05)
        elif "beep" in name:
            x = osc(2093, .22) * env_decay(.22, 3.5)
        elif "timer" in name:
            beep = osc(1200, .09) * env_decay(.09, 3)
            x = seq([beep, beep, beep, osc(1800, .25) * env_decay(.25, 3)], gap=.32)
        elif "filme" in name or "polaroid-ejetando" in name or "zoom" in name or "lente" in name or "tripé" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 900, .8) * env_adsr(dur, .08, .1, .8, .15)
            ticks = np.zeros(int(SR * dur))
            for at in np.arange(.05, dur - .05, .09):
                place(ticks, click(2000, 500) * .5, float(at))
            x = x * .7 + ticks
            if "zoom" in name:
                x += .25 * osc(180, dur, 260, "tri") * env_adsr(dur, .1, .1, .7, .15)
        elif "gravando" in name:
            x = _tone_seq([880, 1320] if "inicio" in name else [1320, 880], .13, "sine", 2.5)
        else:  # obturadores
            x = np.zeros(int(SR * dur))
            place(x, click(3200, 700), 0)
            place(x, click(2300, 480) * .85, dur * .45)
            if "duplo" in name:
                place(x, click(3200, 700) * .9, dur * .75)
            if "longo" in name:
                place(x, filt(noise(rng, dur * .4, "pink"), "lowpass", 800) * .3, dur * .1)
        out.append((name, x, 0.01, "foto / bastidor / registro do momento", -4.0))
    return out


def cat_dinheiro_jogo():
    out = []
    specs = [
        ("moeda", .45), ("moeda-dupla", .7), ("moedas-caindo", 1.1), ("caixa-registradora", 1.0),
        ("jackpot", 1.6), ("level-up", 1.0), ("power-up", .7), ("pulo-jogo", .35),
        ("laser-jogo", .3), ("ponto-marcado", .5), ("vitoria-curta", 1.2), ("derrota", .9),
        ("contagem-pontos", 1.0), ("slot-girando", 1.2), ("premio-grande", 1.8),
        ("compra-confirmada", .7), ("dinheiro-papel", .6), ("cofre-abrindo", 1.1),
        ("cadeado-destrancando", .5), ("bonus", .9), ("estrela-coletada", .6),
        ("coracao-extra", .7), ("recorde", 1.3), ("moeda-grave", .5), ("tesouro-abrindo", 1.4),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        coin = lambda f=1975: partials(f, .4, [1, 1.5, 2.9], [1, .5, .2], 5)
        if name == "moeda" or name == "moeda-grave":
            x = seq([partials(1568 if name == "moeda" else 1047, .12, [1, 2.9], [1, .3], 6),
                     coin(2093 if name == "moeda" else 1568)])
        elif "moedas-caindo" in name:
            x = np.zeros(int(SR * dur))
            for i in range(9):
                place(x, coin(rng.uniform(1600, 2400)) * rng.uniform(.5, 1), i * .1 + rng.uniform(0, .04))
        elif "moeda-dupla" in name:
            x = seq([coin(1975), coin(2349)], gap=.12)
        elif "registradora" in name:
            x = np.zeros(int(SR * dur))
            place(x, partials(2093, .5, [1, 2.76], [1, .4], 4), 0)
            place(x, filt(noise(rng, .45, "pink"), "bandpass", 700, .8) * env_bell(.45, .5), .3)
            place(x, _key_click(rng, .08, 1500, 300), .78)
        elif "jackpot" in name or "premio" in name or "tesouro" in name:
            x = np.zeros(int(SR * dur))
            arp = [523, 659, 784, 1047, 784, 1047, 1319, 1568]
            for i, f in enumerate(arp):
                place(x, osc(f, .22, wave_="tri") * env_decay(.22, 3), i * .11)
            for i in range(6):
                place(x, coin(rng.uniform(1800, 2600)) * .6, .5 + i * .13)
        elif "level-up" in name or "vitoria" in name or "recorde" in name or "bonus" in name:
            x = _tone_seq([523, 659, 784, 1047], dur / 4, "tri", 2)
            x += .3 * _tone_seq([1047, 1319, 1568, 2093], dur / 4, "sine", 3)
        elif "power-up" in name or "estrela" in name or "coracao" in name:
            f0, f1 = {"power-up": (500, 1600), "estrela-coletada": (900, 2400),
                      "coracao-extra": (650, 1300)}[name]
            x = osc(f0, dur, f1, "tri") * env_adsr(dur, .01, .05, .9, .12)
            x += .4 * osc(f0 * 2, dur, f1 * 2) * env_adsr(dur, .01, .05, .7, .12)
            if "coracao" in name:
                beat = osc(58, .2, 44) * env_decay(.2, 4)
                place(x, beat, 0, .8)
                place(x, beat * .75, .28, .8)
        elif "pulo" in name:
            x = osc(300, dur, 900) * env_bell(dur, .5)
        elif "laser" in name:
            x = osc(1800, dur, 200, "square") * env_decay(dur, 3) * .35
        elif "derrota" in name:
            x = _tone_seq([392, 370, 349, 311], dur / 4, "tri", 1.5)
        elif "contagem" in name:
            x = seq([osc(1200 + i * 60, .07) * env_decay(.07, 4) for i in range(12)], gap=.015)
        elif "slot" in name:
            x = np.zeros(int(SR * dur))
            for i in range(14):
                place(x, _key_click(rng, .05, 2200, 600) * .8, i * .07)
            place(x, coin(2093), dur - .35)
        elif "compra" in name:
            x = seq([coin(1760), _tone_seq([880, 1320], .14, "sine", 2.5)], gap=.08)
        elif "papel" in name:
            x = filt(noise(rng, dur), "bandpass", 2600, .7) * env_bell(dur, .45, 1.8)
        elif "cofre" in name or "cadeado" in name:
            x = np.zeros(int(SR * dur))
            for i, at in enumerate([0, .22, .44]):
                place(x, _key_click(rng, .07, 1400 - i * 200, 350), at)
            place(x, partials(880, .6, [1, 2.76, 5.4], [1, .5, .2], 4), dur - .62)
        else:
            x = _tone_seq([784, 1047], .15, "tri", 2.5)
        out.append((name, x, 0.01, "dinheiro / jogo / conquista", -3.0))
    return out


def cat_natureza():
    out = []
    specs = [
        ("vento-suave", 3.0), ("vento-forte", 3.0), ("rajada-vento", 1.8),
        ("chuva-leve", 3.5), ("chuva-forte", 3.5), ("chuva-telhado", 3.0),
        ("trovao-longe", 2.8), ("trovao-perto", 2.2), ("onda-mar", 3.2),
        ("rio-correndo", 3.5), ("fogueira", 3.0), ("folhas-vento", 2.6),
        ("cachoeira", 3.0), ("gotas-agua", 2.0), ("pingo-caverna", 1.6),
        ("brisa-manha", 3.0), ("tempestade", 4.0), ("granizo", 2.4),
        ("neve-passos", 1.8), ("lama-passos", 1.6), ("areia-vento", 2.6),
        ("floresta-ambiente", 4.0), ("noite-grilos-ambiente", 3.0),
        ("trovao-final", 3.4), ("chuva-passando", 4.0),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        t = t_axis(dur)
        if "vento" in name or "brisa" in name or "areia" in name or "folhas" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 600 if "suave" in name or "brisa" in name else 900, .7)
            x *= env_bell(dur, .5, 1.2) * (0.75 + 0.25 * np.sin(2 * np.pi * .4 * t))
            if "folhas" in name or "areia" in name:
                x += .5 * filt(noise(rng, dur), "highpass", 5000) * env_bell(dur, .5, 1.4)
        elif "chuva" in name or "granizo" in name or "tempestade" in name:
            base = filt(noise(rng, dur, "pink"), "lowpass", 2500 if "leve" in name else 4200)
            x = base * env_adsr(dur, .4, .3, .9, .5)
            drops = np.zeros(int(SR * dur))
            for _ in range(int(dur * (30 if "forte" in name or "granizo" in name else 14))):
                at = rng.uniform(0, dur - .05)
                place(drops, filt(noise(rng, .03), "bandpass", rng.uniform(2000, 5000), 2) * env_decay(.03, 8), at, rng.uniform(.2, .7))
            x = x * .8 + drops
            if "tempestade" in name:
                place(x, filt(noise(rng, 2.0, "brown"), "lowpass", 300) * env_bell(2.0, .35), 1.2, 1.2)
            if "passando" in name:
                x *= env_bell(dur, .45, 1.1)
        elif "trovao" in name:
            x = filt(noise(rng, dur, "brown"), "lowpass", 260 if "longe" in name else 520)
            x *= env_bell(dur, .22, 2.2)
            if "perto" in name or "final" in name:
                crack = filt(noise(rng, .25), "bandpass", 1400, .8) * env_decay(.25, 5)
                place(x, crack, .05, .9)
        elif "onda" in name:
            x = filt(noise(rng, dur, "pink"), "lowpass", 1100) * env_bell(dur, .55, 1.5)
            x += .4 * filt(noise(rng, dur), "highpass", 4000) * env_bell(dur, .68, 2.2)
        elif "rio" in name or "cachoeira" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 900 if "rio" in name else 1400, .6)
            x *= env_adsr(dur, .3, .2, .95, .4) * (0.85 + 0.15 * np.sin(2 * np.pi * 1.7 * t))
        elif "fogueira" in name:
            x = filt(noise(rng, dur, "brown"), "lowpass", 500) * .7
            pops = np.zeros(int(SR * dur))
            for _ in range(46):
                place(pops, filt(noise(rng, .025), "bandpass", rng.uniform(800, 3200), 1.6) * env_decay(.025, 9),
                      rng.uniform(0, dur - .03), rng.uniform(.3, 1))
            x = x + pops
        elif "gotas" in name or "pingo" in name:
            x = np.zeros(int(SR * dur))
            for i in range(5 if "gotas" in name else 3):
                f = rng.uniform(900, 1600)
                drop = osc(f, .22, f * .55) * env_decay(.22, 5)
                place(x, reverb_tail(drop, .5, rng)[:int(SR * .6)], i * dur / 5.5, rng.uniform(.6, 1))
        elif "passos" in name:
            x = np.zeros(int(SR * dur))
            for i in range(4):
                step = filt(noise(rng, .22, "pink"), "lowpass", 900 if "neve" in name else 650) * env_decay(.22, 4)
                place(x, step, i * .42, .9)
        elif "floresta" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 700, .7) * .5 * env_adsr(dur, .5, .3, .9, .6)
            for _ in range(7):
                at = rng.uniform(.2, dur - .5)
                f = rng.uniform(2200, 4200)
                chirp = fm(f, .28, 1.0, 1.2, f * rng.uniform(.75, 1.3)) * env_bell(.28, .5, 2)
                place(x, chirp, at, .35)
        elif "grilos" in name:
            x = np.zeros(int(SR * dur))
            for f in (4200, 4600, 5000):
                pulses = (np.sin(2 * np.pi * 22 * t) > .2).astype(float)
                x += osc(f, dur) * pulses * .16 * env_adsr(dur, .4, .2, .9, .5)
            x += .25 * filt(noise(rng, dur, "pink"), "bandpass", 500, .8)
        else:
            x = filt(noise(rng, dur, "pink"), "bandpass", 800, .8) * env_bell(dur, .5)
        out.append((name, x, sync_of(x), "ambiente natural / fundo de cena", -6.0))
    return out


def cat_cidade():
    out = []
    specs = [
        ("carro-passando", 2.2), ("carro-rapido", 1.4), ("buzina-curta", .5),
        ("buzina-longa", 1.1), ("buzina-dupla", .8), ("sirene-policia", 2.6),
        ("sirene-ambulancia", 2.6), ("trem-passando", 3.2), ("metro-chegando", 2.8),
        ("campainha-bicicleta", .8), ("campainha-porta", 1.0), ("elevador-ding", .9),
        ("transito-ambiente", 3.5), ("freada", 1.0), ("motor-ligando", 1.6),
        ("motor-acelerando", 1.8), ("moto-passando", 1.8), ("onibus-freando", 2.0),
        ("porta-carro", .5), ("porta-batendo", .6), ("chaves-tilintando", .9),
        ("aviao-passando", 3.0), ("helicoptero-longe", 3.0), ("obra-britadeira", 2.0),
        ("cidade-noite", 3.5),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        t = t_axis(dur)
        if "passando" in name and "trem" not in name and "aviao" not in name:
            engine_f = 90 if "carro" in name else 140
            x = filt(noise(rng, dur, "pink"), "bandpass", 800, .7) * env_bell(dur, .5, 1.6)
            x += .5 * osc(engine_f, dur, engine_f * .8, "saw") * env_bell(dur, .5, 1.6)
            x = filt(x, "lowpass", 2400)
        elif "buzina" in name:
            horn = (osc(370, dur, wave_="saw") + osc(466, dur, wave_="saw")) * .3
            horn = filt(horn, "bandpass", 900, .8) * env_adsr(dur, .02, .03, .95, .06)
            x = seq([horn, horn], gap=.12) if "dupla" in name else horn
        elif "sirene" in name:
            rate = .35 if "policia" in name else .8
            f = 800 + 450 * np.sin(2 * np.pi * rate * t)
            phase = 2 * np.pi * np.cumsum(f) / SR
            x = np.sin(phase) * .6 * env_adsr(dur, .2, .2, .9, .3)
        elif "trem" in name or "metro" in name:
            x = filt(noise(rng, dur, "brown"), "lowpass", 600) * env_bell(dur, .5, 1.3)
            clacks = np.zeros(int(SR * dur))
            for at in np.arange(.2, dur - .2, .38):
                place(clacks, _key_click(rng, .06, 900, 220), float(at), .8)
                place(clacks, _key_click(rng, .06, 800, 200) * .7, float(at) + .09)
            x = x + clacks
            if "metro" in name:
                x += .3 * osc(1200, dur, 700) * env_bell(dur, .6, 2)
        elif "bicicleta" in name:
            x = seq([partials(2637, .35, [1, 2.76], [1, .4], 5)] * 2, gap=.14)
        elif "campainha-porta" in name:
            x = seq([partials(659, .55, [1, 2.76], [1, .35], 3.5),
                     partials(523, .7, [1, 2.76], [1, .35], 3.5)], gap=.08)
        elif "elevador" in name:
            x = partials(1047, dur, [1, 2.76, 5.4], [1, .4, .15], 3)
        elif "transito" in name or "cidade-noite" in name:
            x = filt(noise(rng, dur, "brown"), "lowpass", 700) * env_adsr(dur, .5, .3, .9, .6)
            for _ in range(4):
                at = rng.uniform(.2, dur - 1.0)
                place(x, filt(noise(rng, .9, "pink"), "bandpass", 700, .8) * env_bell(.9, .5, 1.8), at, .5)
        elif "freada" in name or "onibus" in name:
            x = osc(2400, dur, 1500) * env_bell(dur, .45, 1.7) * .45
            x += .5 * filt(noise(rng, dur, "pink"), "bandpass", 900, .8) * env_bell(dur, .6, 1.6)
        elif "motor" in name:
            if "ligando" in name:
                crank = seq([osc(70, .16, 95, "saw") * env_adsr(.16, .01, .03, .8, .04)] * 4, gap=.05)
                idle = filt(osc(65, .8, 58, "saw"), "lowpass", 500) * env_adsr(.8, .05, .1, .9, .15)
                x = seq([crank, idle])
            else:
                x = filt(osc(65, dur, 190, "saw") + osc(130, dur, 380, "saw") * .5, "lowpass", 1400)
                x *= env_adsr(dur, .08, .1, .95, .2)
        elif "porta" in name:
            x = osc(95, .45, 55) * env_decay(.45, 4)
            place(x, _key_click(rng, .06, 1600, 400), 0, .8)
        elif "chaves" in name:
            x = np.zeros(int(SR * dur))
            for _ in range(16):
                place(x, partials(rng.uniform(3500, 6500), .18, [1, 2.9], [1, .4], 7),
                      rng.uniform(0, dur - .2), rng.uniform(.25, .7))
        elif "aviao" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 600, .7) * env_bell(dur, .5, 1.4)
            x += .3 * osc(220, dur, 180, "tri") * env_bell(dur, .5, 1.4)
        elif "helicoptero" in name:
            chop = (np.sin(2 * np.pi * 13 * t) > -.2).astype(float)
            x = filt(noise(rng, dur, "pink"), "lowpass", 900) * chop * env_bell(dur, .5, 1.3)
        elif "britadeira" in name:
            x = np.zeros(int(SR * dur))
            for at in np.arange(0, dur - .1, .11):
                place(x, _key_click(rng, .07, 1100, 260), float(at), rng.uniform(.7, 1))
            x = filt(x, "lowpass", 2600)
        else:
            x = filt(noise(rng, dur, "pink"), "bandpass", 800, .8) * env_bell(dur, .5)
        out.append((name, x, sync_of(x), "cidade / transporte / rua", -5.0))
    return out


def _chirp(rng, dur=.3, f0=2800, f1=1900):
    return fm(f0, dur, 1.0, 1.4, f1) * env_bell(dur, .45, 2.0)


def cat_animais():
    out = []
    specs = [
        ("passaro-canto", 1.4), ("passaro-pio", .5), ("passaros-manha", 2.6),
        ("coruja", 1.2), ("gato-miado", .9), ("gato-ronrono", 2.0),
        ("cachorro-latido", .7), ("cachorro-latidos", 1.4), ("sapo-coaxo", 1.1),
        ("grilo-solo", 1.8), ("abelha-zumbido", 1.6), ("mosca-zumbido", 1.2),
        ("cavalo-galope", 1.8), ("cavalo-relincho-sintetico", 1.1), ("galo-sintetico", 1.2),
        ("pato-sintetico", .8), ("ovelha-sintetica", 1.0), ("vaca-sintetica", 1.3),
        ("lobo-uivo-sintetico", 2.0), ("elefante-sintetico", 1.4), ("macaco-sintetico", 1.0),
        ("baleia-sintetica", 2.4), ("morcego-cliques", 1.0), ("cigarra", 2.2),
        ("passaro-noturno", 1.6),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        t = t_axis(dur)
        if "passaro-canto" in name or "passaros" in name or "noturno" in name:
            x = np.zeros(int(SR * dur))
            count = 8 if "passaros" in name else 5
            for i in range(count):
                f = rng.uniform(2200, 4600)
                place(x, _chirp(rng, rng.uniform(.12, .3), f, f * rng.uniform(.6, 1.4)),
                      i * dur / count + rng.uniform(0, .08), rng.uniform(.5, 1))
        elif "pio" in name:
            x = seq([_chirp(rng, .14, 3400, 2600), _chirp(rng, .14, 3600, 2800)], gap=.1)
        elif "coruja" in name:
            hoot = lambda f: osc(f, .38, f * .92, "tri") * env_bell(.38, .45, 1.8)
            x = seq([hoot(392), hoot(349)], gap=.25)
        elif "miado" in name:
            base = osc(620, dur, 420, "saw")
            x = filt(base, "bandpass", 1100, 1.1) * env_bell(dur, .4, 1.7)
            x += .4 * filt(osc(1240, dur, 840, "saw"), "bandpass", 2200, 1.2) * env_bell(dur, .4, 1.7)
        elif "ronrono" in name:
            pulse = (np.sin(2 * np.pi * 25 * t) > -.3).astype(float)
            x = filt(osc(55, dur, wave_="tri"), "lowpass", 300) * pulse * env_adsr(dur, .3, .2, .9, .4)
        elif "latido" in name:
            bark = lambda: (filt(noise(rng, .16), "bandpass", 900, .9) * env_decay(.16, 5)
                            + .7 * osc(220, .16, 140, "saw") * env_decay(.16, 5))
            x = seq([bark(), bark()], gap=.16) if "latidos" in name else bark()
            x = filt(x, "lowpass", 3200)
        elif "sapo" in name:
            croak = lambda: osc(140, .28, 110, "square") * (np.sin(2 * np.pi * 28 * t_axis(.28)) > -.2) * env_bell(.28, .5)
            x = filt(seq([croak(), croak(), croak()], gap=.14), "lowpass", 1200)
        elif "grilo" in name or "cigarra" in name:
            f = 4400 if "grilo" in name else 6200
            rate = 20 if "grilo" in name else 55
            pulses = (np.sin(2 * np.pi * rate * t) > .1).astype(float)
            x = osc(f, dur) * pulses * env_adsr(dur, .25, .2, .9, .35) * .7
        elif "abelha" in name or "mosca" in name:
            f = 210 if "abelha" in name else 320
            x = osc(f, dur, f * 1.25, "saw", 9, .01) * env_bell(dur, .5, 1.2)
            x = filt(x, "bandpass", 900, .8)
        elif "galope" in name:
            x = np.zeros(int(SR * dur))
            pattern = [0, .14, .26, .42]
            for cycle in range(3):
                for j, off in enumerate(pattern):
                    place(x, osc(85, .16, 55) * env_decay(.16, 5), cycle * .56 + off, .9 - j * .1)
        elif "relincho" in name:
            x = fm(900, dur, 2.7, 4, 500) * (np.sin(2 * np.pi * 16 * t) > -.4) * env_bell(dur, .45, 1.6)
            x = filt(x, "bandpass", 1400, .9)
        elif "galo" in name:
            notes = [(700, .18), (1050, .3), (900, .22), (650, .4)]
            x = seq([filt(osc(f, d, f * 1.15, "saw"), "bandpass", 1500, 1.0) * env_bell(d, .5) for f, d in notes])
        elif "pato" in name:
            quack = lambda: filt(osc(320, .18, 240, "saw"), "bandpass", 900, 1.2) * env_decay(.18, 4)
            x = seq([quack(), quack(), quack()], gap=.1)
        elif "ovelha" in name:
            x = filt(osc(380, dur, 330, "saw", 13, .02), "bandpass", 1000, 1.0) * env_bell(dur, .45, 1.6)
        elif "vaca" in name:
            x = filt(osc(160, dur, 120, "saw", 5, .01), "bandpass", 650, 1.0) * env_bell(dur, .45, 1.6)
        elif "lobo" in name:
            x = osc(420, dur, 720, "tri", 5, .006) * env_bell(dur, .55, 1.5)
            x += .3 * osc(840, dur, 1440, "tri", 5, .006) * env_bell(dur, .55, 1.5)
        elif "elefante" in name:
            x = fm(520, dur, 1.9, 3.5, 880) * env_bell(dur, .45, 1.7)
            x = filt(x, "bandpass", 1200, .9)
        elif "macaco" in name:
            x = seq([_chirp(rng, .16, rng.uniform(900, 1500), rng.uniform(600, 900)) for _ in range(5)], gap=.06)
            x = filt(x, "bandpass", 1300, .9)
        elif "baleia" in name:
            x = osc(320, dur, 540, "sine", 3, .01) * env_bell(dur, .5, 1.4)
            x = reverb_tail(x, .8, rng)
        elif "morcego" in name:
            x = np.zeros(int(SR * dur))
            for i in range(10):
                place(x, osc(7200, .04, 4800) * env_decay(.04, 6), i * .09, .8)
        else:
            x = _chirp(rng, dur)
        out.append((name, x, sync_of(x), "animal (sintético, estilizado)", -5.0))
    return out


def cat_voz_corpo():
    out = []
    specs = [
        ("batida-coracao", 1.2), ("batida-coracao-rapida", 1.2), ("respiracao", 2.0),
        ("suspiro-sintetico", 1.2), ("assobio", .9), ("assobio-melodia", 1.6),
        ("palma-unica", .35), ("palmas", 1.4), ("estalo-dedos", .3),
        ("passos-madeira", 1.6), ("passos-concreto", 1.6), ("tosse-sintetica", .7),
        ("espirro-sintetico", .8), ("risada-sintetica", 1.2), ("beijo-pop", .35),
        ("estomago-ronco", 1.1), ("engolir-sintetico", .6), ("bocejo-sintetico", 1.4),
        ("hum-cantarolado", 1.6), ("grito-sintetico", .9), ("sussurro-ruido", 1.4),
        ("batida-peito", .5), ("estalo-lingua", .3), ("soluco-sintetico", .8),
        ("aplauso-final", 2.0),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        t = t_axis(dur)
        if "coracao" in name:
            beat = lambda: osc(58, .22, 42) * env_decay(.22, 4)
            gap = .28 if "rapida" in name else .5
            x = seq([beat(), beat() * .75, beat(), beat() * .75], gap=gap)
        elif "respiracao" in name or "suspiro" in name or "sussurro" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 900, .8)
            x *= env_bell(dur, .42 if "suspiro" in name else .5, 1.5)
            if "respiracao" in name:
                x *= .7 + .3 * np.sin(2 * np.pi * .45 * t)
        elif "assobio" in name:
            if "melodia" in name:
                x = seq([osc(f, .32, f * 1.02, "sine", 6, .004) * env_bell(.32, .5)
                         for f in (1568, 1760, 2093, 1760)], gap=.03)
            else:
                x = osc(1800, dur, 2400, "sine", 6, .004) * env_bell(dur, .5, 1.6)
        elif "palma" in name or "aplauso" in name:
            clap = lambda: filt(noise(rng, .14), "bandpass", 1600, .8) * env_decay(.14, 6)
            if "unica" in name:
                x = clap()
            else:
                x = np.zeros(int(SR * dur))
                for _ in range(26 if "aplauso" in name else 12):
                    place(x, clap(), rng.uniform(0, dur - .16), rng.uniform(.4, 1))
        elif "estalo" in name:
            x = filt(noise(rng, .09), "bandpass", 3200 if "dedos" in name else 1800, 2) * env_decay(.09, 9)
            x += .5 * osc(900 if "dedos" in name else 600, .09, 400) * env_decay(.09, 10)
        elif "passos" in name:
            x = np.zeros(int(SR * dur))
            for i in range(4):
                f = 140 if "madeira" in name else 100
                step = osc(f, .18, f * .6) * env_decay(.18, 5)
                place(step, filt(noise(rng, .1), "bandpass", 1200, 1) * env_decay(.1, 7), 0, .5)
                place(x, step, i * .4, .95)
        elif "tosse" in name or "espirro" in name:
            burst = lambda d, c: filt(noise(rng, d), "bandpass", c, .8) * env_decay(d, 5)
            x = seq([burst(.16, 900), burst(.2, 750)], gap=.12) if "tosse" in name else \
                seq([filt(noise(rng, .3, "pink"), "bandpass", 800, .8) * env_bell(.3, .7),
                     burst(.28, 1400)], gap=.02)
        elif "risada" in name:
            ha = lambda f: filt(osc(f, .14, f * .8, "saw"), "bandpass", 1100, 1.1) * env_bell(.14, .45)
            x = seq([ha(f) for f in (520, 480, 450, 420, 400)], gap=.07)
        elif "beijo" in name:
            x = osc(900, .18, 350) * env_decay(.18, 5)
            place(x, filt(noise(rng, .05), "bandpass", 3000, 2) * env_decay(.05, 8), 0, .6)
        elif "estomago" in name:
            x = fm(75, dur, 2.3, 5, 55) * env_bell(dur, .5, 1.5)
            x = filt(x, "lowpass", 420)
        elif "engolir" in name:
            x = osc(420, .3, 180) * env_bell(.3, .5)
            x = seq([x, osc(300, .22, 150) * env_bell(.22, .5)], gap=.08)
        elif "bocejo" in name:
            x = filt(osc(300, dur, 210, "saw"), "bandpass", 750, 1.0) * env_bell(dur, .5, 1.5)
            x += .4 * filt(noise(rng, dur, "pink"), "bandpass", 900, .8) * env_bell(dur, .5, 1.5)
        elif "hum" in name:
            x = seq([filt(osc(f, .36, wave_="tri", vibrato_hz=5, vibrato_depth=.004), "lowpass", 900)
                     * env_bell(.36, .5) for f in (262, 330, 392, 330)], gap=.02)
        elif "grito" in name:
            x = filt(osc(700, dur, 1150, "saw", 7, .01), "bandpass", 1500, .9) * env_bell(dur, .4, 1.8)
        elif "peito" in name:
            x = osc(80, .4, 50) * env_decay(.4, 4)
            place(x, filt(noise(rng, .1), "bandpass", 700, 1) * env_decay(.1, 7), 0, .7)
        elif "soluco" in name:
            hic = lambda: osc(650, .12, 950) * env_decay(.12, 5)
            x = seq([hic(), hic()], gap=.3)
        else:
            x = filt(noise(rng, dur, "pink"), "bandpass", 900, .8) * env_bell(dur, .5)
        out.append((name, x, sync_of(x), "corpo / gesto humano (sintético, sem voz real)", -5.0))
    return out


def cat_musica():
    out = []
    notes = [("do", 261.63), ("re", 293.66), ("mi", 329.63), ("fa", 349.23),
             ("sol", 392.0), ("la", 440.0), ("si", 493.88), ("do-agudo", 523.25)]
    for label, f in notes:
        x = partials(f, 1.4, [1, 2, 3, 4], [1, .45, .2, .08], 2.6)
        out.append((f"piano-{label}", x, 0.005, "nota de piano (sintetizada)", -3.0))
    rng = rng_for("musica")
    extras = [
        ("piano-acorde-do", seq([partials(f, 1.8, [1, 2, 3], [1, .4, .15], 2.2)
                                  for f in (261.63, 329.63, 392)], gap=0)),
        ("violao-dedilhado", seq([pluck(f, .7, rng) for f in (196, 247, 294, 392)], gap=.02)),
        ("violao-acorde", sum(pluck(f, 1.6, rng) for f in (164.8, 196, 247, 330))),
        ("baixo-nota", osc(82.4, 1.0, 80, "tri") * env_decay(1.0, 2.2)),
        ("baixo-808", osc(55, 1.4, 38) * env_decay(1.4, 2.4)),
        ("bateria-bumbo", osc(130, .45, 45) * env_decay(.45, 4)),
        ("bateria-caixa", filt(noise(rng, .28), "bandpass", 1900, .8) * env_decay(.28, 6)
         + .5 * osc(190, .28, 150, "tri") * env_decay(.28, 6)),
        ("bateria-chimbal-fechado", filt(noise(rng, .07), "highpass", 8000) * env_decay(.07, 9)),
        ("bateria-chimbal-aberto", filt(noise(rng, .5), "highpass", 8000) * env_decay(.5, 4)),
        ("bateria-tom", osc(150, .6, 95, "tri") * env_decay(.6, 3.4)),
        ("prato-crash", filt(noise(rng, 1.6), "highpass", 5500) * env_decay(1.6, 2.6)),
        ("xilofone-nota", partials(1047, .8, [1, 3.9, 9.2], [1, .35, .12], 4.5)),
        ("harpa-arpejo", seq([partials(f, .9, [1, 2, 3], [1, .35, .12], 3)
                              for f in (523, 659, 784, 1047, 1319)], gap=-0.0)),
        ("cordas-pad", filt(sum(osc(f, 2.4, wave_="saw", vibrato_hz=5, vibrato_depth=.003)
                                for f in (262, 330, 392)) * .3, "lowpass", 2200)
         * env_adsr(2.4, .5, .3, .85, .6)),
        ("trompete-nota", filt(osc(466, 1.1, wave_="saw", vibrato_hz=5.5, vibrato_depth=.005),
                               "bandpass", 1400, .8) * env_adsr(1.1, .06, .1, .85, .2)),
        ("sintetizador-pad", filt(sum(osc(f * d, 2.4, wave_="saw") for f in (220, 277, 330)
                                      for d in (1, 1.004)) * .22, "lowpass", 1800)
         * env_adsr(2.4, .6, .3, .85, .7)),
        ("stinger-orquestral", None),  # montado abaixo
    ]
    for name, x in extras:
        if name == "piano-acorde-do":
            # acorde simultâneo, não sequência
            x = sum(partials(f, 1.8, [1, 2, 3], [1, .4, .15], 2.2) for f in (261.63, 329.63, 392))
        if name == "harpa-arpejo":
            x = np.zeros(int(SR * 1.6))
            for i, f in enumerate((523, 659, 784, 1047, 1319)):
                place(x, partials(f, .9, [1, 2, 3], [1, .35, .12], 3), i * .13)
        if name == "stinger-orquestral":
            x = sum(filt(osc(f, 1.4, wave_="saw"), "lowpass", 2600) for f in (196, 233, 294, 392)) * .3
            x *= env_adsr(1.4, .01, .25, .55, .6)
            place(x, osc(65, 1.2, 45) * env_decay(1.2, 2.6), 0, .9)
        out.append((name, x, 0.01, "instrumento / stinger musical (sintetizado)", -3.0))
    return out


def cat_cinema():
    out = []
    specs = [
        ("braam-grave", 2.6), ("braam-curto", 1.4), ("drone-sombrio", 3.2),
        ("drone-tensao", 3.0), ("hit-trailer", 1.8), ("hit-reverso", 1.6),
        ("riser-trailer", 3.0), ("boom-trailer", 2.8), ("raspagem-metal", 1.4),
        ("batida-trailer", 1.6), ("coro-sintetico", 2.8), ("relogio-tensao", 2.4),
        ("whoosh-hit", 1.6), ("slam-final", 3.0), ("sub-drop", 2.0),
        ("metal-gongo", 2.6), ("sino-grave-cinema", 2.8), ("vento-sombrio", 3.0),
        ("pulso-tensao", 2.4), ("corda-dissonante", 2.2), ("impacto-eco", 2.6),
        ("revelacao-brilho", 1.8), ("porta-cinema", 1.6), ("passos-corredor", 2.2),
        ("final-epico", 3.4),
    ]
    for name, dur in specs:
        rng = rng_for(name)
        t = t_axis(dur)
        if "braam" in name:
            x = sum(osc(f * d, dur, wave_="saw") for f in (55, 82.4, 110) for d in (1, 1.006, .994)) * .22
            x = filt(x, "lowpass", 900) * env_adsr(dur, .35, .4, .8, .7)
            x += .8 * osc(41, dur, 36) * env_adsr(dur, .2, .4, .8, .7)
        elif "drone" in name:
            base = 49 if "sombrio" in name else 65
            x = sum(osc(base * r, dur, wave_="tri") for r in (1, 1.5, 2.02)) * .35
            x *= env_adsr(dur, .6, .4, .9, .8) * (.85 + .15 * np.sin(2 * np.pi * .3 * t))
            if "tensao" in name:
                x += .25 * osc(base * 2.94, dur, wave_="sine") * env_adsr(dur, .8, .4, .7, .8)
        elif "hit-reverso" in name:
            hit = osc(70, 1.0, 45) * env_decay(1.0, 3)
            x = seq([sweep_noise(rng, .7, 300, 3500) * np.linspace(.05, 1, int(SR * .7)) ** 2, hit])
        elif "hit" in name or "slam" in name or "boom" in name or "impacto" in name:
            x = osc(58, dur, 34) * env_decay(dur, 2.2)
            place(x, filt(noise(rng, .3), "lowpass", 1000) * env_decay(.3, 6), 0, .8)
            x = reverb_tail(x, 1.2, rng)
        elif "riser" in name:
            x = sweep_noise(rng, dur, 200, 4200) * np.linspace(.04, 1, int(SR * dur)) ** 1.8
            x += .5 * osc(55, dur, 110, "saw") * np.linspace(.04, 1, int(SR * dur)) ** 2
            x = filt(x, "lowpass", 4500)
        elif "raspagem" in name:
            x = filt(noise(rng, dur), "bandpass", 3200, 3) * env_bell(dur, .5, 1.5)
            x += .4 * fm(1400, dur, 2.76, 5, 900) * env_bell(dur, .5, 1.6)
        elif "batida-trailer" in name:
            beat = lambda: osc(52, .5, 40) * env_decay(.5, 3)
            x = seq([beat(), beat() * .8, beat()], gap=.42)
        elif "coro" in name:
            x = sum(filt(osc(f, dur, wave_="saw", vibrato_hz=4.8, vibrato_depth=.004),
                         "bandpass", 850, 1.0) for f in (220, 262, 330)) * .55
            x *= env_adsr(dur, .6, .4, .85, .8)
        elif "relogio" in name:
            x = np.zeros(int(SR * dur))
            for i, at in enumerate(np.arange(0, dur - .1, .5)):
                place(x, _key_click(rng, .05, 2800 if i % 2 == 0 else 2100, 700), float(at), .9)
            x += .3 * osc(49, dur) * env_adsr(dur, .4, .3, .8, .6)
        elif "whoosh-hit" in name:
            x = np.zeros(int(SR * dur))
            place(x, sweep_noise(rng, .8, 300, 4200) * env_bell(.8, .8, 1.6), 0)
            place(x, osc(60, .8, 38) * env_decay(.8, 3), .72)
        elif "sub-drop" in name:
            x = osc(110, dur, 30) * env_adsr(dur, .02, .3, .9, .5)
        elif "gongo" in name or "sino-grave" in name:
            f = 98 if "gongo" in name else 174
            x = partials(f, dur, [1, 1.48, 2.09, 2.94, 4.2], [1, .7, .5, .3, .18], 1.8)
            x = reverb_tail(x, .8, rng)
        elif "vento-sombrio" in name:
            x = filt(noise(rng, dur, "pink"), "bandpass", 420, .8) * env_bell(dur, .5, 1.2)
            x += .3 * osc(65, dur, 58, "tri") * env_bell(dur, .5, 1.3)
        elif "pulso" in name:
            gate = (np.sin(2 * np.pi * (1.5 + 2.5 * t / dur) * t) > .3).astype(float)
            x = osc(440, dur, wave_="tri") * gate * np.linspace(.25, 1, len(t)) * .7
        elif "dissonante" in name:
            x = sum(filt(osc(f, dur, wave_="saw", vibrato_hz=6, vibrato_depth=.006),
                         "lowpass", 3000) for f in (466, 494, 622)) * .28
            x *= env_adsr(dur, .25, .3, .8, .6)
        elif "revelacao" in name:
            x = np.zeros(int(SR * dur))
            for i, f in enumerate((1047, 1319, 1568, 2093)):
                place(x, partials(f, 1.0, [1, 2.76], [1, .3], 3), i * .16)
            place(x, sweep_noise(rng, 1.0, 800, 6000) * env_bell(1.0, .4, 1.8) * .5, 0)
        elif "porta" in name:
            x = filt(osc(180, 1.0, 120, "saw", 3, .01), "bandpass", 700, 1.4) * env_bell(1.0, .5, 1.5)
            x = seq([x, osc(75, .5, 48) * env_decay(.5, 4)], gap=.02)
        elif "passos" in name:
            x = np.zeros(int(SR * dur))
            for i in range(5):
                step = osc(72, .3, 48) * env_decay(.3, 3.6)
                place(x, reverb_tail(step, .5, rng)[:int(SR * .55)], i * .44, .95)
        elif "final-epico" in name:
            x = sum(osc(f * d, dur, wave_="saw") for f in (55, 110, 165) for d in (1, 1.005)) * .2
            x = filt(x, "lowpass", 1100) * env_adsr(dur, .15, .5, .75, 1.0)
            place(x, osc(41, 2.6, 32) * env_decay(2.6, 1.8), 0, .95)
            x = reverb_tail(x, 1.0, rng)
        else:
            x = osc(60, dur, 40) * env_decay(dur, 2.4)
        sync = round(dur - .05, 3) if "riser" in name else (0.72 if "whoosh-hit" in name else 0.02)
        out.append((name, x, sync, "trailer / cinema / momento épico", -1.5))
    return out


CATEGORIES = [
    ("transicoes-whoosh", cat_whoosh),
    ("impactos", cat_impactos),
    ("risers-e-quedas", cat_risers),
    ("interface-ui", cat_ui),
    ("teclado-e-mouse", cat_teclado),
    ("digital-e-glitch", cat_glitch),
    ("camera-e-foto", cat_camera),
    ("dinheiro-e-jogo", cat_dinheiro_jogo),
    ("natureza-e-ambiente", cat_natureza),
    ("cidade-e-transporte", cat_cidade),
    ("animais", cat_animais),
    ("voz-e-corpo", cat_voz_corpo),
    ("musica-e-instrumentos", cat_musica),
    ("cinema-e-trailer", cat_cinema),
]


def write_wav(path: Path, x: np.ndarray):
    pcm = np.clip(x, -1, 1)
    frames = (pcm * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(frames)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    default_out = Path(__file__).resolve().parent.parent / "assets" / "sfx-library"
    ap.add_argument("--out", type=Path, default=default_out)
    ap.add_argument("--only", help="categorias separadas por vírgula")
    args = ap.parse_args()

    only = set(args.only.split(",")) if args.only else None
    catalog = []
    for cat_name, fn in CATEGORIES:
        if only and cat_name not in only:
            continue
        cat_dir = args.out / cat_name
        cat_dir.mkdir(parents=True, exist_ok=True)
        for name, sig, sync, uso, peak_db in fn():
            x, level = finalize(sig, peak_db)
            fname = f"{name}.wav"
            write_wav(cat_dir / fname, x)
            catalog.append({
                "arquivo": f"{cat_name}/{fname}",
                "categoria": cat_name,
                "duracao_s": round(len(x) / SR, 3),
                "sync_point_s": sync if sync is not None else sync_of(x),
                "uso_sugerido": uso,
                "nivel_pico_dbfs": level,
                "sample_rate_hz": SR,
                "canais": 1,
                "bits": 16,
                "origem": "sintetizado por código (scripts/make_sfx_library.py)",
                "licenca": "MIT + Commons Clause",
            })
        print(f"{cat_name}: {sum(1 for c in catalog if c['categoria'] == cat_name)} sons")

    args.out.mkdir(parents=True, exist_ok=True)
    if only and (args.out / "catalog.json").exists():
        # --only regenera categorias sem apagar o resto do catálogo
        old = json.loads((args.out / "catalog.json").read_text(encoding="utf-8"))
        catalog = [c for c in old if c["categoria"] not in only] + catalog
        order = {name: i for i, (name, _) in enumerate(CATEGORIES)}
        catalog.sort(key=lambda c: (order.get(c["categoria"], 99), c["arquivo"]))
    (args.out / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(args.out / "catalog.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(catalog[0].keys()))
        writer.writeheader()
        writer.writerows(catalog)
    total_mb = sum((args.out / c["arquivo"]).stat().st_size for c in catalog) / 1e6
    print(f"TOTAL: {len(catalog)} sons, {total_mb:.1f} MB em {args.out}")


if __name__ == "__main__":
    main()
