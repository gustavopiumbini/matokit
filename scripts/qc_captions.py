#!/usr/bin/env python3
"""Valida legenda SRT/ASS: tempos crescentes, sobreposição, CPS e linhas longas.

Uso: python3 scripts/qc_captions.py legenda.srt [--cps-max 20] [--linha-max 42]
Sai com código 1 se houver erro (tempo invertido/sobreposição); avisos não reprovam.
"""
import argparse, re, sys
from pathlib import Path

def parse_srt(texto):
    cues = []
    blocos = re.split(r"\n\s*\n", texto.strip())
    for bloco in blocos:
        linhas = [l for l in bloco.strip().splitlines() if l.strip()]
        tempo = next((l for l in linhas if "-->" in l), None)
        if not tempo:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", tempo)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        inicio = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        fim = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        corpo = [l for l in linhas if "-->" not in l and not l.strip().isdigit()]
        cues.append((inicio, fim, corpo))
    return cues

def parse_ass(texto):
    cues = []
    for linha in texto.splitlines():
        if not linha.startswith("Dialogue:"):
            continue
        partes = linha[len("Dialogue:"):].split(",", 9)
        if len(partes) < 10:
            continue
        def tempo(s):
            m = re.match(r"(\d+):(\d+):(\d+)[.](\d+)", s.strip())
            if not m:
                return None
            h, mi, se, cs = (int(x) for x in m.groups())
            return h*3600 + mi*60 + se + cs/100
        inicio, fim = tempo(partes[1]), tempo(partes[2])
        if inicio is None or fim is None:
            continue
        corpo = re.sub(r"\{[^}]*\}", "", partes[9]).replace("\\N", "\n")
        cues.append((inicio, fim, corpo.splitlines()))
    return cues

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legenda")
    parser.add_argument("--cps-max", type=float, default=20, help="caracteres/segundo máximo (aviso)")
    parser.add_argument("--linha-max", type=int, default=42, help="caracteres por linha máximo (aviso)")
    args = parser.parse_args()

    arquivo = Path(args.legenda)
    if not arquivo.exists():
        sys.exit(f"arquivo não encontrado: {arquivo}")
    texto = arquivo.read_text(encoding="utf-8-sig", errors="replace")
    cues = parse_ass(texto) if arquivo.suffix.lower() in (".ass", ".ssa") else parse_srt(texto)
    if not cues:
        print(f"Nenhuma cue encontrada em {arquivo.name} — formato não reconhecido.")
        return 1

    erros, avisos = [], []
    anterior_fim = -1.0
    for i, (inicio, fim, corpo) in enumerate(cues, 1):
        rotulo = f"cue {i} ({inicio:.2f}s–{fim:.2f}s)"
        if fim <= inicio:
            erros.append(f"{rotulo}: fim menor ou igual ao início")
        if inicio < anterior_fim:
            erros.append(f"{rotulo}: sobrepõe a cue anterior (termina {anterior_fim:.2f}s)")
        anterior_fim = max(anterior_fim, fim)
        texto_cue = " ".join(corpo).strip()
        if not texto_cue:
            avisos.append(f"{rotulo}: texto vazio")
            continue
        duracao = max(fim - inicio, 0.01)
        cps = len(texto_cue) / duracao
        if cps > args.cps_max:
            avisos.append(f"{rotulo}: {cps:.0f} CPS acima de {args.cps_max:.0f} — rápido demais p/ ler")
        for linha in corpo:
            if len(linha) > args.linha_max:
                avisos.append(f"{rotulo}: linha com {len(linha)} caracteres (máx {args.linha_max}): {linha[:50]}…")
        if len(corpo) > 2:
            avisos.append(f"{rotulo}: {len(corpo)} linhas (ideal ≤2)")

    print(f"# QC legendas — {arquivo.name}: {len(cues)} cues\n")
    print("## Erros");  print("\n".join(f"- ❌ {e}" for e in erros) or "- nenhum")
    print("\n## Avisos"); print("\n".join(f"- ⚠️ {a}" for a in avisos) or "- nenhum")
    print(f"\n**Veredito: {'REPROVADO' if erros else 'APROVADO'}**")
    return 1 if erros else 0

if __name__ == "__main__":
    raise SystemExit(main())
