#!/usr/bin/env bash
# Confere o ambiente do Matokit. Não instala nada.
# Uso: bash scripts/check_env.sh
set -u

case "$(uname -s)" in
  Darwin) SO="macOS" ;;
  Linux)  SO="Linux" ;;
  *)      SO="$(uname -s)" ;;
esac
echo "Ambiente ($SO) — nada será instalado, isto é só conferência:"
echo

checar() { # nome comando instalacao obrigatorio
  if command -v "$2" >/dev/null 2>&1; then
    echo "[ok  ] $1 ($(command -v "$2"))"
  elif [ "$4" = "sim" ]; then
    echo "[FALTA] $1 — instalar: $3"
  else
    echo "[falta] $1 (opcional) — instalar: $3"
  fi
}

if [ "$SO" = "macOS" ]; then
  checar ffmpeg  ffmpeg  "brew install ffmpeg" sim
  checar ffprobe ffprobe "brew install ffmpeg" sim
  checar chrome  "Google Chrome" "brew install --cask google-chrome" nao
  checar blender blender "brew install --cask blender" nao
  checar yt-dlp  yt-dlp  "brew install yt-dlp" nao
else
  checar ffmpeg  ffmpeg  "sudo apt install ffmpeg" sim
  checar ffprobe ffprobe "sudo apt install ffmpeg" sim
  checar chromium chromium "sudo apt install chromium-browser" nao
  checar blender blender "sudo apt install blender" nao
  checar yt-dlp  yt-dlp  "pip install yt-dlp" nao
fi
checar python3 python3 "instale Python 3.10+ (python.org)" sim
checar whisper whisper "pip install faster-whisper" nao

if command -v python3 >/dev/null 2>&1; then
  for modulo in numpy PIL playwright; do
    if python3 -c "import $modulo" >/dev/null 2>&1; then
      echo "[ok  ] python:$modulo"
    else
      echo "[falta] python:$modulo (opcional) — instalar: pip install ${modulo/PIL/Pillow}"
    fi
  done
  echo
  echo "Relatório completo: python3 scripts/check_env.py"
fi
