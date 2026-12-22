#!/usr/bin/env python3
"""Mapa de silêncios de um vídeo/áudio (ffmpeg silencedetect).

Base do corte automático: mostra onde estão os silêncios, quanto tempo
dá para economizar e sugere os trechos para manter.

Uso:
    python3 silence_report.py bruto.mp4
    python3 silence_report.py bruto.mp4 --noise -35dB --min 0.4 --json
"""
import argparse
import json
import re
import shutil
import subprocess
import sys


def duration_of(path: str) -> float:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json",
           "-show_format", path]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"ERRO: ffprobe falhou para '{path}':\n{out.stderr.strip()}")
    return float(json.loads(out.stdout)["format"]["duration"])


def silences(path: str, noise: str, min_dur: float) -> list[tuple[float, float]]:
    af = f"silencedetect=noise={noise}:d={min_dur}"
    cmd = ["ffmpeg", "-v", "info", "-i", path, "-af", af, "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    starts = [float(m) for m in
              re.findall(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)", result.stderr)]
    ends = [float(m) for m in
            re.findall(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)", result.stderr)]
    pairs: list[tuple[float, float]] = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else s  # silêncio até o fim pode não fechar
        pairs.append((s, e))
    return pairs


def main() -> None:
    ap = argparse.ArgumentParser(description="Mapa de silêncios para corte automático.")
    ap.add_argument("file", help="arquivo de vídeo ou áudio")
    ap.add_argument("--noise", default="-35dB",
                    help="limiar de silêncio (padrão: -35dB; ambiente barulhento: -30dB)")
    ap.add_argument("--min", type=float, default=0.4, dest="min_dur",
                    help="duração mínima do silêncio em segundos (padrão: 0.4)")
    ap.add_argument("--pad", type=float, default=0.08,
                    help="respiro mantido em cada borda do corte (padrão: 0.08s)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    args = ap.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ERRO: ffmpeg/ffprobe não encontrados no PATH. Instale o ffmpeg.")

    dur = duration_of(args.file)
    sils = silences(args.file, args.noise, args.min_dur)
    # fecha silêncio aberto no fim do arquivo
    sils = [(s, dur if e <= s else e) for s, e in sils]

    total_silence = sum(e - s for s, e in sils)
    # trechos para manter = complemento dos silêncios, com respiro
    keep: list[tuple[float, float]] = []
    cursor = 0.0
    for s, e in sils:
        a, b = cursor, min(dur, s + args.pad)
        if b - a > 0.05:
            keep.append((round(a, 2), round(b, 2)))
        cursor = max(0.0, e - args.pad)
    if dur - cursor > 0.05:
        keep.append((round(cursor, 2), round(dur, 2)))
    kept = sum(b - a for a, b in keep)

    if args.json:
        print(json.dumps({
            "file": args.file, "duration": round(dur, 2),
            "noise": args.noise, "min_silence": args.min_dur,
            "silences": [{"start": round(s, 2), "end": round(e, 2),
                          "duration": round(e - s, 2)} for s, e in sils],
            "keep_segments": [{"start": a, "end": b} for a, b in keep],
            "estimated_final_duration": round(kept, 2),
        }, indent=2, ensure_ascii=False))
        return

    print(f"Arquivo : {args.file}  ({dur:.2f}s)")
    print(f"Silêncios ({args.noise}, mín. {args.min_dur}s): {len(sils)} "
          f"totalizando {total_silence:.2f}s")
    for s, e in sils:
        print(f"  {s:7.2f}s -> {e:7.2f}s  ({e - s:.2f}s)")
    print(f"\nTrechos para manter: {len(keep)}")
    for a, b in keep:
        print(f"  {a:7.2f}s -> {b:7.2f}s  ({b - a:.2f}s)")
    print(f"\nDuração estimada após o corte: {kept:.2f}s "
          f"(economia de {dur - kept:.2f}s)")


if __name__ == "__main__":
    main()
