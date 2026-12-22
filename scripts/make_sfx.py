#!/usr/bin/env python3
"""Sintetiza efeitos sonoros WAV (só stdlib: math + wave + random).

Gera ~24 efeitos de cinema/social prontos para a skill som-de-cinema:
boom, impacto, subida, descida, whoosh, whoosh-reverso, pop, clique,
sino, flash, trovao, lamina, vidro, laser, camera, moeda, pulso,
batida-coracao, glitch, estalo, tecla, notificacao, vento, riser-tensao.

Uso:
    python3 make_sfx.py --out sfx/
    python3 make_sfx.py --out sfx/ --only boom,whoosh,pop
    python3 make_sfx.py --list
"""
import argparse
import math
import random
import struct
import sys
import wave
from pathlib import Path

SR = 44100  # taxa de amostragem


# ---------- blocos básicos ----------
def n_samples(seconds: float) -> int:
    return max(1, int(SR * seconds))


def env_exp(i: int, n: int, decay: float = 4.0) -> float:
    """Envelope exponencial decrescente (ataque instantâneo)."""
    return math.exp(-decay * i / n)


def env_adsr(i: int, n: int, attack: float = 0.02, release: float = 0.3) -> float:
    t = i / n
    if t < attack:
        return t / attack
    if t > 1 - release:
        return max(0.0, (1 - t) / release)
    return 1.0


def sine(freq: float, seconds: float, decay: float = 4.0,
         freq_end: float | None = None, amp: float = 1.0) -> list[float]:
    n = n_samples(seconds)
    out, phase = [], 0.0
    for i in range(n):
        f = freq if freq_end is None else freq + (freq_end - freq) * (i / n)
        phase += 2 * math.pi * f / SR
        out.append(amp * math.sin(phase) * env_exp(i, n, decay))
    return out


def noise(seconds: float, decay: float = 4.0, amp: float = 1.0,
          seed: int = 42, smooth: float = 0.0) -> list[float]:
    """Ruído branco; smooth>0 aplica passa-baixa simples (0..0.98)."""
    rng = random.Random(seed)
    n = n_samples(seconds)
    out, last = [], 0.0
    for i in range(n):
        x = rng.uniform(-1, 1)
        last = smooth * last + (1 - smooth) * x if smooth else x
        out.append(amp * last * env_exp(i, n, decay))
    return out


def mix(*tracks: list[float]) -> list[float]:
    n = max((len(t) for t in tracks), default=0)
    out = [0.0] * n
    for track in tracks:
        for i, x in enumerate(track):
            out[i] += x
    return out


def delay(track: list[float], seconds: float) -> list[float]:
    return [0.0] * n_samples(seconds) + track


def scale(track: list[float], gain: float) -> list[float]:
    return [x * gain for x in track]


def reverse(track: list[float]) -> list[float]:
    return list(reversed(track))


def apply_env(track: list[float], attack: float, release: float) -> list[float]:
    n = len(track)
    return [x * env_adsr(i, n, attack, release) for i, x in enumerate(track)]


# ---------- efeitos ----------
def fx_boom() -> list[float]:
    return mix(sine(90, 1.6, decay=3.0, freq_end=32, amp=1.0),
               noise(0.5, decay=8, amp=0.35, seed=1, smooth=0.85))


def fx_impacto() -> list[float]:
    return mix(sine(140, 0.7, decay=6, freq_end=45, amp=1.0),
               noise(0.25, decay=10, amp=0.6, seed=2, smooth=0.5))


def fx_subida() -> list[float]:  # riser
    n = n_samples(1.8)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = 120 * (2 ** (3 * t))  # sobe 3 oitavas
        phase += 2 * math.pi * f / SR
        out.append(0.7 * math.sin(phase) * (t ** 1.5))
    return mix(out, scale(noise(1.8, decay=0.1, amp=0.25, seed=3, smooth=0.7), 1.0))


def fx_descida() -> list[float]:
    return reverse(fx_subida())


def fx_whoosh() -> list[float]:
    n = n_samples(0.7)
    base = noise(0.7, decay=0.1, amp=1.0, seed=4, smooth=0.75)
    # envelope em sino: cresce e cai
    return [x * math.sin(math.pi * i / n) ** 2 for i, x in enumerate(base)]


def fx_whoosh_reverso() -> list[float]:
    base = noise(0.9, decay=0.1, amp=1.0, seed=5, smooth=0.75)
    n = len(base)
    return [x * (i / n) ** 2 for i, x in enumerate(base)]  # cresce até o corte


def fx_pop() -> list[float]:
    return sine(600, 0.12, decay=9, freq_end=180, amp=0.9)


def fx_clique() -> list[float]:
    return mix(noise(0.03, decay=6, amp=0.8, seed=6),
               sine(2200, 0.04, decay=8, amp=0.4))


def fx_sino() -> list[float]:
    return mix(sine(1568, 1.4, decay=3.5, amp=0.6),
               sine(2093, 1.1, decay=4.5, amp=0.35),
               sine(2637, 0.8, decay=6, amp=0.2))


def fx_flash() -> list[float]:
    return mix(noise(0.35, decay=7, amp=0.7, seed=7, smooth=0.3),
               sine(5200, 0.3, decay=7, freq_end=900, amp=0.35))


def fx_trovao() -> list[float]:
    base = noise(2.4, decay=1.6, amp=1.0, seed=8, smooth=0.97)
    return mix(base, sine(55, 2.0, decay=2.0, freq_end=30, amp=0.7))


def fx_lamina() -> list[float]:  # espada/faca cortando o ar
    n = n_samples(0.45)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = 3200 - 1800 * t
        phase += 2 * math.pi * f / SR
        out.append(0.5 * math.sin(phase) * math.sin(math.pi * t))
    return mix(out, scale(fx_whoosh(), 0.5))


def fx_vidro() -> list[float]:  # vidro quebrando: rajadas curtas agudas
    rng = random.Random(9)
    tracks = []
    for _ in range(14):
        f = rng.uniform(2500, 6500)
        tracks.append(delay(sine(f, 0.25, decay=10, amp=rng.uniform(0.15, 0.4)),
                            rng.uniform(0, 0.35)))
    tracks.append(noise(0.12, decay=8, amp=0.5, seed=9))
    return mix(*tracks)


def fx_laser() -> list[float]:
    return sine(1800, 0.35, decay=3, freq_end=120, amp=0.8)


def fx_camera() -> list[float]:  # obturador: dois cliques
    return mix(fx_clique(), delay(scale(fx_clique(), 0.8), 0.09))


def fx_moeda() -> list[float]:
    return mix(sine(1976, 0.5, decay=6, amp=0.5),
               delay(sine(2637, 0.6, decay=5, amp=0.5), 0.07))


def fx_pulso() -> list[float]:  # pulso grave ritmado (4 batidas)
    beat = sine(65, 0.28, decay=5, freq_end=40, amp=1.0)
    return mix(*[delay(beat, i * 0.5) for i in range(4)])


def fx_batida_coracao() -> list[float]:
    lub = sine(58, 0.18, decay=6, freq_end=38, amp=1.0)
    dub = scale(sine(52, 0.15, decay=6, freq_end=36, amp=1.0), 0.75)
    one = mix(lub, delay(dub, 0.22))
    return mix(one, delay(one, 0.95))


def fx_glitch() -> list[float]:
    rng = random.Random(10)
    out: list[float] = []
    while len(out) < n_samples(0.5):
        seg = rng.randint(200, 1800)
        f = rng.choice([110, 220, 440, 880, 1320, 55])
        kind = rng.random()
        for i in range(seg):
            if kind < 0.5:
                out.append(0.6 * (1 if math.sin(2 * math.pi * f * i / SR) >= 0 else -1))
            else:
                out.append(rng.uniform(-0.7, 0.7))
    return apply_env(out[:n_samples(0.5)], 0.01, 0.15)


def fx_estalo() -> list[float]:  # estalo de dedo
    return mix(noise(0.05, decay=9, amp=0.9, seed=11, smooth=0.35),
               sine(1500, 0.05, decay=10, amp=0.3))


def fx_tecla() -> list[float]:  # tecla de teclado (3 toques)
    key = mix(noise(0.04, decay=8, amp=0.7, seed=12, smooth=0.4),
              sine(900, 0.05, decay=9, amp=0.25))
    return mix(key, delay(key, 0.13), delay(scale(key, 0.9), 0.27))


def fx_notificacao() -> list[float]:
    return mix(sine(880, 0.35, decay=5, amp=0.55),
               delay(sine(1318, 0.45, decay=4.5, amp=0.55), 0.12))


def fx_vento() -> list[float]:
    n = n_samples(2.2)
    base = noise(2.2, decay=0.1, amp=0.9, seed=13, smooth=0.92)
    return [x * math.sin(math.pi * i / n) ** 1.5 for i, x in enumerate(base)]


def fx_riser_tensao() -> list[float]:  # corda subindo, tensão
    n = n_samples(2.2)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = 196 * (2 ** (1.5 * t)) * (1 + 0.004 * math.sin(2 * math.pi * 6 * i / SR))
        phase += 2 * math.pi * f / SR
        out.append(0.55 * math.sin(phase) * (0.25 + 0.75 * t))
    return out


EFFECTS = {
    "boom": fx_boom, "impacto": fx_impacto, "subida": fx_subida,
    "descida": fx_descida, "whoosh": fx_whoosh,
    "whoosh-reverso": fx_whoosh_reverso, "pop": fx_pop, "clique": fx_clique,
    "sino": fx_sino, "flash": fx_flash, "trovao": fx_trovao,
    "lamina": fx_lamina, "vidro": fx_vidro, "laser": fx_laser,
    "camera": fx_camera, "moeda": fx_moeda, "pulso": fx_pulso,
    "batida-coracao": fx_batida_coracao, "glitch": fx_glitch,
    "estalo": fx_estalo, "tecla": fx_tecla, "notificacao": fx_notificacao,
    "vento": fx_vento, "riser-tensao": fx_riser_tensao,
}


def write_wav(path: Path, samples: list[float]) -> None:
    peak = max((abs(x) for x in samples), default=0.0) or 1.0
    gain = 0.89 / peak  # normaliza para -1 dBFS
    frames = b"".join(
        struct.pack("<h", int(max(-1.0, min(1.0, x * gain)) * 32767))
        for x in samples
    )
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(frames)


def main() -> None:
    ap = argparse.ArgumentParser(description="Sintetiza efeitos sonoros WAV (stdlib).")
    ap.add_argument("--out", default="sfx", help="pasta de saída (padrão: sfx)")
    ap.add_argument("--only", default=None,
                    help="só estes efeitos, separados por vírgula (ex.: boom,whoosh)")
    ap.add_argument("--list", action="store_true", help="lista os efeitos e sai")
    args = ap.parse_args()

    if args.list:
        print("\n".join(sorted(EFFECTS)))
        return

    names = list(EFFECTS)
    if args.only:
        names = [n.strip() for n in args.only.split(",") if n.strip()]
        unknown = [n for n in names if n not in EFFECTS]
        if unknown:
            sys.exit(f"ERRO: efeito(s) desconhecido(s): {', '.join(unknown)}\n"
                     f"Disponíveis: {', '.join(sorted(EFFECTS))}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        samples = EFFECTS[name]()
        dest = out_dir / f"{name}.wav"
        write_wav(dest, samples)
        print(f"  {dest}  ({len(samples) / SR:.2f}s)")
    print(f"{len(names)} efeito(s) gerado(s) em {out_dir}/")


if __name__ == "__main__":
    main()
