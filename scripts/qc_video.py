#!/usr/bin/env python3
"""QC de vídeo final: ffprobe, loudness, contact sheet e trechos parados.

Uso:
  python3 scripts/qc_video.py final.mp4 [--frames 12] [--sheet contato.jpg]
                              [--relatorio qc.md] [--sem-audio-ok]
Saída: relatório markdown no stdout (e em arquivo, se --relatorio).
"""
import argparse, json, re, subprocess, sys
from fractions import Fraction
from pathlib import Path

def rodar(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def probe(arquivo):
    saida = rodar(["ffprobe", "-v", "quiet", "-print_format", "json",
                   "-show_format", "-show_streams", str(arquivo)])
    if saida.returncode != 0:
        sys.exit(f"ffprobe falhou em {arquivo}: {saida.stderr.strip()}")
    return json.loads(saida.stdout)

def loudness(arquivo):
    """Mede integrated loudness e true peak via loudnorm print_format=json."""
    saida = rodar(["ffmpeg", "-i", str(arquivo), "-vn",
                   "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json",
                   "-f", "null", "-"])
    achados = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", saida.stderr, re.S)
    if not achados:
        return None
    dados = json.loads(achados[-1])
    return {"integrado_lufs": float(dados["input_i"]),
            "true_peak_dbtp": float(dados["input_tp"]),
            "lra": float(dados["input_lra"])}

def trechos_parados(arquivo, duracao):
    """Detecção simples: freezedetect do ffmpeg (ruído -60dB, mínimo 1s)."""
    saida = rodar(["ffmpeg", "-i", str(arquivo),
                   "-vf", "freezedetect=n=-60dB:d=1", "-an", "-f", "null", "-"])
    inicios = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", saida.stderr)]
    fins = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", saida.stderr)]
    trechos = []
    for i, inicio in enumerate(inicios):
        fim = fins[i] if i < len(fins) else duracao
        trechos.append((inicio, fim))
    return trechos

def contact_sheet(arquivo, destino, frames, duracao):
    if duracao <= 0:
        return False
    fps = frames / duracao
    colunas = 4
    linhas = (frames + colunas - 1) // colunas
    filtro = f"fps={fps:.4f},scale=270:-1,tile={colunas}x{linhas}"
    saida = rodar(["ffmpeg", "-y", "-i", str(arquivo), "-vf", filtro,
                   "-frames:v", "1", str(destino)])
    return saida.returncode == 0 and Path(destino).exists()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video")
    parser.add_argument("--frames", type=int, default=12, help="frames da contact sheet")
    parser.add_argument("--sheet", default=None, help="arquivo da contact sheet (jpg)")
    parser.add_argument("--relatorio", default=None, help="salvar relatório markdown aqui")
    parser.add_argument("--sem-audio-ok", action="store_true", help="não reprovar vídeo sem áudio")
    args = parser.parse_args()

    arquivo = Path(args.video)
    if not arquivo.exists():
        sys.exit(f"arquivo não encontrado: {arquivo}")
    dados = probe(arquivo)
    video = next((s for s in dados["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in dados["streams"] if s["codec_type"] == "audio"), None)
    if not video:
        sys.exit("nenhum stream de vídeo encontrado")
    duracao = float(dados["format"].get("duration", 0))
    fps = float(Fraction(video.get("avg_frame_rate", "0/1") or "0/1"))
    largura, altura = video["width"], video["height"]
    orientacao = "vertical" if altura > largura else ("horizontal" if largura > altura else "quadrado")

    problemas, avisos = [], []
    if fps and abs(fps - round(fps)) > 0.01:
        avisos.append(f"fps não inteiro ({fps:.3f}) — confira se é intencional")
    if min(largura, altura) < 720:
        avisos.append(f"resolução baixa ({largura}x{altura}) para entrega final")

    loud = loudness(arquivo) if audio else None
    if not audio and not args.sem_audio_ok:
        problemas.append("sem stream de áudio")
    if loud:
        if not (-16 <= loud["integrado_lufs"] <= -12):
            avisos.append(f"loudness {loud['integrado_lufs']:.1f} LUFS fora da faixa -16..-12 (alvo -14)")
        if loud["true_peak_dbtp"] > -1:
            problemas.append(f"true peak {loud['true_peak_dbtp']:.1f} dBTP acima de -1")

    parados = trechos_parados(arquivo, duracao)
    for inicio, fim in parados:
        if fim - inicio >= 2:
            avisos.append(f"trecho parado {inicio:.1f}s–{fim:.1f}s ({fim-inicio:.1f}s)")

    sheet_ok = None
    if args.sheet:
        sheet_ok = contact_sheet(arquivo, args.sheet, args.frames, duracao)
        if not sheet_ok:
            avisos.append("contact sheet não foi gerada")

    linhas = [f"# QC — {arquivo.name}", "",
              f"- Resolução: {largura}x{altura} ({orientacao})",
              f"- FPS: {fps:.3f}".rstrip("0").rstrip("."),
              f"- Duração: {duracao:.2f}s",
              f"- Vídeo: {video['codec_name']}" + (f" · Áudio: {audio['codec_name']} {audio.get('sample_rate','?')} Hz" if audio else " · sem áudio")]
    if loud:
        linhas.append(f"- Loudness: {loud['integrado_lufs']:.1f} LUFS · true peak {loud['true_peak_dbtp']:.1f} dBTP · LRA {loud['lra']:.1f}")
    linhas.append(f"- Trechos parados (≥1s): {len(parados)}" +
                  (": " + ", ".join(f"{i:.1f}–{f:.1f}s" for i, f in parados) if parados else ""))
    if args.sheet:
        linhas.append(f"- Contact sheet: {args.sheet}" + ("" if sheet_ok else " (falhou)"))
    linhas += ["", "## Problemas"] + ([f"- ❌ {p}" for p in problemas] or ["- nenhum"])
    linhas += ["", "## Avisos"] + ([f"- ⚠️ {a}" for a in avisos] or ["- nenhum"])
    linhas += ["", f"**Veredito: {'REPROVADO' if problemas else 'APROVADO'}**"]
    relatorio = "\n".join(linhas) + "\n"
    print(relatorio)
    if args.relatorio:
        Path(args.relatorio).write_text(relatorio, encoding="utf-8")
    return 1 if problemas else 0

if __name__ == "__main__":
    raise SystemExit(main())
