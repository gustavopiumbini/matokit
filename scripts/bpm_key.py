#!/usr/bin/env python3
"""Estima BPM e tom de uma trilha (para cortar no ritmo / sincronizar impactos).

Usa librosa se estiver instalado. Sem librosa, avisa como instalar e sai
sem erro feio — o resto do pack funciona sem este script.

Uso:
    python3 bpm_key.py trilha.mp3
    pip install librosa   # uma vez só
"""
import argparse
import sys


# Perfis de Krumhansl-Schmuckler para estimar o tom a partir do cromagrama
MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
NOTES_PT = ["Dó", "Dó#", "Ré", "Ré#", "Mi", "Fá", "Fá#", "Sol", "Sol#", "Lá", "Lá#", "Si"]


def estimate_key(chroma_mean) -> tuple[str, str]:
    import numpy as np

    best, best_score = ("?", "?"), -1e9
    for shift in range(12):
        rolled = np.roll(chroma_mean, -shift)
        for profile, mode in ((MAJOR, "maior"), (MINOR, "menor")):
            score = float(np.corrcoef(rolled, profile)[0, 1])
            if score > best_score:
                best, best_score = (NOTES[shift], mode), score
    note, mode = best
    return note, mode


def main() -> None:
    ap = argparse.ArgumentParser(description="BPM e tom de uma trilha (librosa).")
    ap.add_argument("file", help="arquivo de áudio (mp3, wav, m4a...)")
    args = ap.parse_args()

    try:
        import librosa
        import numpy as np
    except ImportError:
        print("librosa não está instalado — este é o único script do pack "
              "que precisa dele.")
        print("Para habilitar a análise de BPM/tom:")
        print("    pip install librosa")
        print("Sem ele, corte pelo ouvido ou peça os impactos nos cortes "
              "detectados por detect_cuts.py.")
        return

    try:
        y, sr = librosa.load(args.file, mono=True)
    except Exception as exc:  # arquivo ilegível, formato estranho etc.
        sys.exit(f"ERRO: não consegui ler '{args.file}': {exc}")

    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    note, mode = estimate_key(chroma.mean(axis=1))
    duration = librosa.get_duration(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beats, sr=sr)

    print(f"Arquivo : {args.file}  ({duration:.1f}s)")
    print(f"BPM     : {bpm:.1f}  (batida a cada {60 / bpm:.3f}s)")
    print(f"Tom     : {note} {mode} ({NOTES_PT[NOTES.index(note)]} {mode})")
    if len(beat_times):
        preview = ", ".join(f"{t:.2f}" for t in beat_times[:12])
        print(f"Batidas : {preview}{' ...' if len(beat_times) > 12 else ''}")
        print("Dica: alinhe cortes e impactos a esses tempos para o vídeo "
              "'dançar' com a trilha.")


if __name__ == "__main__":
    main()
