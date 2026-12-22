#!/usr/bin/env python3
"""Renderiza um template HTML animado em sequência de frames PNG.

Contrato do template: a página expõe `window.renderFrame(t)` (t de 0 a 1)
ou lê o parâmetro `?t=0.5` da URL e desenha o frame correspondente.
Os templates de templates/ já seguem esse contrato.

Motor: Playwright se estiver instalado; senão, Chrome/Chromium headless
com --screenshot (um processo por frame, mais lento mas sem dependência).

Uso:
    python3 render_html_frames.py templates/particle_film.html --frames 90 --out frames/
    python3 render_html_frames.py anim.html --frames 150 --width 1080 --height 1920
Depois monte o vídeo:
    ffmpeg -framerate 30 -i frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p video.mp4
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote


def find_chrome() -> str | None:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
        "chrome",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for cand in candidates:
        if not cand:
            continue
        found = shutil.which(cand)
        if found:
            return found
        if Path(cand).exists():
            return cand
    return None


def render_with_playwright(html: Path, frames: int, out: Path,
                           width: int, height: int) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    url = html.resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(url)
        page.wait_for_timeout(300)
        for i in range(frames):
            t = i / max(1, frames - 1)
            page.evaluate(f"window.renderFrame && window.renderFrame({t})")
            page.screenshot(path=str(out / f"frame_{i:04d}.png"))
            if i % 30 == 0 or i == frames - 1:
                print(f"  frame {i + 1}/{frames}")
        browser.close()
    return True


def render_with_chrome(html: Path, frames: int, out: Path,
                       width: int, height: int) -> bool:
    chrome = find_chrome()
    if not chrome:
        return False
    base = html.resolve().as_uri()
    for i in range(frames):
        t = i / max(1, frames - 1)
        url = f"{base}?t={quote(f'{t:.5f}')}"
        dest = out / f"frame_{i:04d}.png"
        cmd = [
            chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            "--virtual-time-budget=2000",
            f"--screenshot={dest}", url,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 or not dest.exists():
            # Chrome antigo não conhece --headless=new; tenta --headless
            cmd[1] = "--headless"
            result = subprocess.run(cmd, capture_output=True, text=True)
        if not dest.exists():
            print(f"ERRO: Chrome falhou no frame {i}:\n{result.stderr.strip()[-500:]}",
                  file=sys.stderr)
            return False
        if i % 30 == 0 or i == frames - 1:
            print(f"  frame {i + 1}/{frames}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description="Renderiza HTML animado em frames PNG.")
    ap.add_argument("html", help="arquivo HTML do template")
    ap.add_argument("--frames", type=int, default=90, help="quantidade de frames")
    ap.add_argument("--out", default="frames", help="pasta de saída")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30,
                    help="só para mostrar o comando de montagem no fim")
    args = ap.parse_args()

    html = Path(args.html)
    if not html.exists():
        sys.exit(f"ERRO: arquivo não encontrado: {html}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print(f"Renderizando {args.frames} frames de {html} "
          f"({args.width}x{args.height}) -> {out}/")
    ok = render_with_playwright(html, args.frames, out, args.width, args.height)
    if ok:
        print("Motor: Playwright")
    else:
        print("Playwright não encontrado; usando Chrome headless "
              "(instale com: pip install playwright && playwright install chromium)")
        ok = render_with_chrome(html, args.frames, out, args.width, args.height)
        if ok:
            print("Motor: Chrome headless")
    if not ok:
        sys.exit("ERRO: nenhum motor de render disponível. Instale o Google "
                 "Chrome ou o Playwright, ou defina CHROME_BIN.")

    print(f"\nPronto. Monte o vídeo com:")
    print(f"  ffmpeg -framerate {args.fps} -i {out}/frame_%04d.png "
          f"-c:v libx264 -crf 18 -pix_fmt yuv420p video.mp4")


if __name__ == "__main__":
    main()
