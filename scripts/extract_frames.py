#!/usr/bin/env python3
"""Extrai frames de um vídeo e, opcionalmente, monta uma contact sheet.

Ideal para aprovação por frames e para estudar um vídeo de referência.

Uso:
    python3 extract_frames.py video.mp4 --count 12 --out frames/ --sheet
    python3 extract_frames.py video.mp4 --every 2 --out frames/
    python3 extract_frames.py video.mp4 --at 0,1.5,3,7.25 --out frames/
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def duration_of(path: str) -> float:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json",
           "-show_format", path]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"ERRO: ffprobe falhou para '{path}':\n{out.stderr.strip()}")
    return float(json.loads(out.stdout)["format"]["duration"])


def extract_one(src: str, t: float, dest: Path, width: int) -> bool:
    vf = f"scale={width}:-2" if width else "null"
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src,
           "-frames:v", "1", "-vf", vf, "-y", str(dest)]
    return subprocess.run(cmd).returncode == 0 and dest.exists()


def make_sheet(frames: list[Path], dest: Path, cols: int) -> bool:
    """Monta grade com o filtro tile do ffmpeg (sem PIL)."""
    if not frames:
        return False
    rows = math.ceil(len(frames) / cols)
    # concat demuxer com lista de imagens
    list_file = dest.with_suffix(".txt")
    list_file.write_text("".join(f"file '{f.resolve()}'\n" for f in frames),
                         encoding="utf-8")
    cmd = ["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0",
           "-i", str(list_file),
           "-vf", f"tile={cols}x{rows}:margin=8:padding=8",
           "-frames:v", "1", "-y", str(dest)]
    ok = subprocess.run(cmd).returncode == 0 and dest.exists()
    list_file.unlink(missing_ok=True)
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description="Extrai frames de um vídeo (+ contact sheet).")
    ap.add_argument("file", help="arquivo de vídeo")
    ap.add_argument("--count", type=int, default=12,
                    help="quantos frames igualmente espaçados (padrão: 12)")
    ap.add_argument("--every", type=float, default=None,
                    help="um frame a cada N segundos (ignora --count)")
    ap.add_argument("--at", default=None,
                    help="tempos exatos em segundos, separados por vírgula (ex.: 0,1.5,3)")
    ap.add_argument("--out", default="frames", help="pasta de saída (padrão: frames)")
    ap.add_argument("--width", type=int, default=540,
                    help="largura dos frames em px, 0 = original (padrão: 540)")
    ap.add_argument("--sheet", action="store_true", help="monta contact sheet (grade)")
    ap.add_argument("--cols", type=int, default=4, help="colunas da contact sheet")
    args = ap.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ERRO: ffmpeg/ffprobe não encontrados no PATH. Instale o ffmpeg.")

    dur = duration_of(args.file)
    if args.at:
        times = [float(x) for x in args.at.split(",") if x.strip()]
    elif args.every:
        times, t = [], 0.0
        while t < dur:
            times.append(t)
            t += args.every
    else:
        n = max(1, args.count)
        # evita o último instante exato (frame vazio): usa centros dos intervalos
        times = [dur * (i + 0.5) / n for i in range(n)]

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    frames: list[Path] = []
    for i, t in enumerate(times):
        dest = out_dir / f"frame_{i:03d}_{t:07.2f}s.jpg"
        if extract_one(args.file, t, dest, args.width):
            frames.append(dest)
            print(f"  {dest}  (t={t:.2f}s)")
        else:
            print(f"  ! falhou em t={t:.2f}s", file=sys.stderr)

    print(f"{len(frames)} frame(s) em {out_dir}/ (duração do vídeo: {dur:.2f}s)")

    if args.sheet and frames:
        sheet = out_dir / "contact-sheet.jpg"
        if make_sheet(frames, sheet, args.cols):
            print(f"Contact sheet: {sheet}")
        else:
            print("! Não consegui montar a contact sheet.", file=sys.stderr)


if __name__ == "__main__":
    main()
