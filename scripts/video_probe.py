#!/usr/bin/env python3
"""Mostra informações de um vídeo/áudio usando ffprobe (só stdlib + ffprobe).

Uso:
    python3 video_probe.py video.mp4
    python3 video_probe.py video.mp4 --json
"""
import argparse
import json
import shutil
import subprocess
import sys


def probe(path: str) -> dict:
    if not shutil.which("ffprobe"):
        sys.exit("ERRO: ffprobe não encontrado no PATH. Instale o ffmpeg.")
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"ERRO: ffprobe falhou para '{path}':\n{result.stderr.strip()}")
    return json.loads(result.stdout)


def fps_of(stream: dict) -> float:
    rate = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    try:
        num, den = rate.split("/")
        return float(num) / float(den) if float(den) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def fmt_duration(seconds: float) -> str:
    m, s = divmod(seconds, 60)
    return f"{int(m):02d}:{s:05.2f} ({seconds:.2f}s)"


def main() -> None:
    ap = argparse.ArgumentParser(description="Informações de um arquivo de mídia (ffprobe).")
    ap.add_argument("file", help="arquivo de vídeo ou áudio")
    ap.add_argument("--json", action="store_true", help="imprime o JSON bruto do ffprobe")
    args = ap.parse_args()

    data = probe(args.file)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return

    fmt = data.get("format", {})
    print(f"Arquivo : {args.file}")
    print(f"Formato : {fmt.get('format_long_name', fmt.get('format_name', '?'))}")
    duration = float(fmt.get("duration", 0) or 0)
    print(f"Duração : {fmt_duration(duration)}")
    size = int(fmt.get("size", 0) or 0)
    print(f"Tamanho : {size / 1_048_576:.2f} MB")
    bitrate = int(fmt.get("bit_rate", 0) or 0)
    if bitrate:
        print(f"Bitrate : {bitrate / 1000:.0f} kbps (total)")

    for stream in data.get("streams", []):
        kind = stream.get("codec_type", "?")
        codec = stream.get("codec_name", "?")
        if kind == "video":
            w, h = stream.get("width", "?"), stream.get("height", "?")
            orient = ""
            if isinstance(w, int) and isinstance(h, int):
                orient = "vertical 9:16" if h > w else ("horizontal 16:9" if w > h else "quadrado")
            print(f"Vídeo   : {codec} {w}x{h} {orient} @ {fps_of(stream):.2f} fps, "
                  f"pix_fmt={stream.get('pix_fmt', '?')}")
        elif kind == "audio":
            print(f"Áudio   : {codec} {stream.get('sample_rate', '?')} Hz, "
                  f"{stream.get('channels', '?')} canal(is), "
                  f"{int(stream.get('bit_rate', 0) or 0) // 1000} kbps")
        else:
            print(f"Stream  : {kind} ({codec})")


if __name__ == "__main__":
    main()
