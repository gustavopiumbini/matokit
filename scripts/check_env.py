#!/usr/bin/env python3
"""Confere o ambiente do Matokit. Não instala nada.

Reporta ok/falta para ffmpeg, ffprobe, python, numpy/PIL, Chrome/Chromium/
Playwright, Blender, whisper e yt-dlp, com o comando de instalação por SO.
Uso: python3 scripts/check_env.py [--json]
"""
import argparse, importlib.util, json, platform, shutil, subprocess, sys

SO = platform.system()  # Darwin, Linux, Windows

INSTALAR = {
    "ffmpeg":   {"Darwin": "brew install ffmpeg", "Linux": "sudo apt install ffmpeg", "Windows": "winget install Gyan.FFmpeg"},
    "ffprobe":  {"Darwin": "brew install ffmpeg", "Linux": "sudo apt install ffmpeg", "Windows": "winget install Gyan.FFmpeg"},
    "numpy":    {"*": "pip install numpy"},
    "PIL":      {"*": "pip install Pillow"},
    "chrome":   {"Darwin": "brew install --cask google-chrome", "Linux": "sudo apt install chromium-browser", "Windows": "winget install Google.Chrome"},
    "playwright": {"*": "pip install playwright && playwright install chromium"},
    "blender":  {"Darwin": "brew install --cask blender", "Linux": "sudo apt install blender", "Windows": "winget install BlenderFoundation.Blender"},
    "whisper":  {"*": "pip install faster-whisper  (ou: pip install openai-whisper)"},
    "yt-dlp":   {"Darwin": "brew install yt-dlp", "Linux": "pip install yt-dlp", "Windows": "winget install yt-dlp.yt-dlp"},
}

def comando(nome):
    tabela = INSTALAR.get(nome, {})
    return tabela.get(SO) or tabela.get("*") or "veja a documentação da ferramenta"

def versao(cmd):
    try:
        saida = subprocess.run([cmd, "-version"], capture_output=True, text=True, timeout=10)
        linha = (saida.stdout or saida.stderr).strip().splitlines()
        return linha[0][:80] if linha else ""
    except Exception:
        return ""

def checar():
    itens = []
    def add(nome, ok, detalhe="", obrigatorio=True):
        itens.append({"nome": nome, "ok": bool(ok), "detalhe": detalhe,
                      "obrigatorio": obrigatorio,
                      "instalar": None if ok else comando(nome)})
    for ferramenta in ("ffmpeg", "ffprobe"):
        caminho = shutil.which(ferramenta)
        add(ferramenta, caminho, versao(ferramenta) if caminho else "não encontrado no PATH")
    add("python", sys.version_info >= (3, 10), platform.python_version())
    for modulo in ("numpy", "PIL"):
        add(modulo, importlib.util.find_spec(modulo) is not None,
            "importável" if importlib.util.find_spec(modulo) else "módulo ausente", obrigatorio=False)
    chrome = next((shutil.which(c) for c in
                   ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
                   if shutil.which(c)), None)
    add("chrome", chrome, chrome or "Chrome/Chromium não encontrado", obrigatorio=False)
    add("playwright", importlib.util.find_spec("playwright") is not None,
        "importável" if importlib.util.find_spec("playwright") else "módulo ausente", obrigatorio=False)
    blender = shutil.which("blender")
    add("blender", blender, blender or "só necessário p/ produto-3d em 3D real", obrigatorio=False)
    whisper = shutil.which("whisper") or importlib.util.find_spec("faster_whisper") or importlib.util.find_spec("whisper")
    add("whisper", whisper, "disponível" if whisper else "transcrição indisponível", obrigatorio=False)
    ytdlp = shutil.which("yt-dlp") or importlib.util.find_spec("yt_dlp")
    add("yt-dlp", ytdlp, "disponível" if ytdlp else "download de referência indisponível", obrigatorio=False)
    return itens

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    args = parser.parse_args()
    itens = checar()
    if args.json:
        print(json.dumps({"sistema": SO, "itens": itens}, ensure_ascii=False, indent=2))
    else:
        print(f"Ambiente ({SO}) — nada será instalado, isto é só conferência:\n")
        for item in itens:
            marca = "ok  " if item["ok"] else ("FALTA" if item["obrigatorio"] else "falta")
            print(f"[{marca}] {item['nome']:<12} {item['detalhe']}")
            if not item["ok"]:
                print(f"        instalar: {item['instalar']}")
        faltam = [i["nome"] for i in itens if not i["ok"] and i["obrigatorio"]]
        print("\n" + ("Tudo que é obrigatório está presente." if not faltam
                      else f"Faltam itens obrigatórios: {', '.join(faltam)}"))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
