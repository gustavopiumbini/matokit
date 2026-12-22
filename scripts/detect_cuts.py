#!/usr/bin/env python3
"""Detecta cortes/mudanças de cena de um vídeo (ffmpeg scene detection).

Útil para estudar o ritmo de um vídeo de referência: quantos cortes,
de quanto em quanto tempo, onde estão as viradas.

Uso:
    python3 detect_cuts.py referencia.mp4
    python3 detect_cuts.py referencia.mp4 --threshold 0.3 --json
"""
import argparse
import json
import re
import shutil
import subprocess
import sys


def detect(path: str, threshold: float) -> list[float]:
    # select='gt(scene,T)' + metadata=print imprime pts_time de cada corte
    vf = f"select='gt(scene,{threshold})',metadata=print"
    cmd = ["ffmpeg", "-v", "info", "-i", path, "-vf", vf,
           "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    times = [float(m) for m in
             re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", result.stderr)]
    # remove duplicados muito próximos (< 0.1s)
    clean: list[float] = []
    for t in sorted(times):
        if not clean or t - clean[-1] > 0.1:
            clean.append(t)
    return clean


def duration_of(path: str) -> float:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json",
           "-show_format", path]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"ERRO: ffprobe falhou para '{path}':\n{out.stderr.strip()}")
    return float(json.loads(out.stdout)["format"]["duration"])


def main() -> None:
    ap = argparse.ArgumentParser(description="Detecta cortes de cena de um vídeo.")
    ap.add_argument("file", help="arquivo de vídeo")
    ap.add_argument("--threshold", type=float, default=0.4,
                    help="sensibilidade 0-1; menor = mais cortes (padrão: 0.4)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    args = ap.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ERRO: ffmpeg/ffprobe não encontrados no PATH. Instale o ffmpeg.")
    if not 0 < args.threshold < 1:
        sys.exit("ERRO: --threshold deve estar entre 0 e 1 (ex.: 0.4).")

    dur = duration_of(args.file)
    cuts = detect(args.file, args.threshold)
    bounds = [0.0] + cuts + [dur]
    shots = [round(bounds[i + 1] - bounds[i], 2) for i in range(len(bounds) - 1)]

    if args.json:
        print(json.dumps({
            "file": args.file, "duration": round(dur, 2),
            "threshold": args.threshold, "cuts": [round(c, 2) for c in cuts],
            "shots_seconds": shots,
        }, indent=2, ensure_ascii=False))
        return

    print(f"Arquivo : {args.file}  ({dur:.2f}s, threshold={args.threshold})")
    print(f"Cortes  : {len(cuts)}  ->  {len(shots)} planos")
    if shots:
        print(f"Plano médio: {sum(shots) / len(shots):.2f}s | "
              f"mais curto: {min(shots):.2f}s | mais longo: {max(shots):.2f}s")
    print("\nLinha do tempo:")
    for i, shot in enumerate(shots):
        start = bounds[i]
        bar = "#" * max(1, int(shot * 4))
        print(f"  plano {i + 1:>2}  {start:6.2f}s  ({shot:5.2f}s) {bar}")
    if not cuts:
        print("\nNenhum corte detectado. Tente --threshold 0.25 para vídeos "
              "com transições suaves.")


if __name__ == "__main__":
    main()
