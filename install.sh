#!/usr/bin/env bash
# Instalador do Matokit, skills de vídeo para Claude Code (macOS/Linux)
# - Copia skills/* para ~/.claude/skills (com backup se já existir)
# - Verifica ffmpeg/ffprobe/python3/Chrome/Blender e lista o que falta
# - Nunca aborta por falta de dependência: instala o que dá e avisa o resto.
set -u

PACK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$PACK_DIR/skills"
DEST_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
STAMP="$(date +%Y%m%d-%H%M%S)"
MISSING=()

echo "== Matokit — instalador =="
echo "Origem : $SRC_DIR"
echo "Destino: $DEST_DIR"
echo

if [ ! -d "$SRC_DIR" ]; then
  echo "ERRO: pasta skills/ não encontrada ao lado do instalador."
  echo "Rode o install.sh de dentro da pasta do pack descompactado."
  exit 1
fi

mkdir -p "$DEST_DIR" || { echo "ERRO: não consegui criar $DEST_DIR"; exit 1; }

installed=0
for skill_path in "$SRC_DIR"/*/; do
  [ -d "$skill_path" ] || continue
  name="$(basename "$skill_path")"
  if [ ! -f "$skill_path/SKILL.md" ]; then
    echo "  ! $name: sem SKILL.md, pulando."
    continue
  fi
  if [ -e "$DEST_DIR/$name" ]; then
    backup="$DEST_DIR/$name.backup-$STAMP"
    mv "$DEST_DIR/$name" "$backup"
    echo "  ~ $name já existia -> backup em $backup"
  fi
  cp -R "$skill_path" "$DEST_DIR/$name"
  echo "  + $name instalada"
  installed=$((installed + 1))
done

echo
echo "$installed skill(s) instalada(s) em $DEST_DIR"
echo
echo "== Verificando dependências =="

check() { # nome, comando, dica
  if command -v "$2" >/dev/null 2>&1; then
    echo "  OK      $1 ($(command -v "$2"))"
  else
    echo "  FALTA   $1 — $3"
    MISSING+=("$1: $3")
  fi
}

check "ffmpeg"  ffmpeg  "macOS: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg"
check "ffprobe" ffprobe "vem junto com o ffmpeg"
check "python3" python3 "instale em python.org (3.10+)"

# Chrome / Chromium (vários nomes e caminhos possíveis)
CHROME=""
for cand in "${CHROME_BIN:-}" google-chrome google-chrome-stable chromium chromium-browser \
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
            "/Applications/Chromium.app/Contents/MacOS/Chromium"; do
  [ -n "$cand" ] || continue
  if command -v "$cand" >/dev/null 2>&1 || [ -x "$cand" ]; then CHROME="$cand"; break; fi
done
if [ -n "$CHROME" ]; then
  echo "  OK      Chrome ($CHROME)"
else
  echo "  FALTA   Chrome — instale em google.com/chrome (ou defina CHROME_BIN)"
  MISSING+=("Chrome: instale em google.com/chrome")
fi

# Blender é opcional
if command -v blender >/dev/null 2>&1 || [ -x "/Applications/Blender.app/Contents/MacOS/Blender" ]; then
  echo "  OK      Blender (opcional, para produto-3d)"
else
  echo "  opcional Blender não encontrado — produto-3d usará o modo 2.5D."
  echo "           Para 3D real: blender.org"
fi

echo
if [ "${#MISSING[@]}" -eq 0 ]; then
  echo "Tudo pronto. Abra o Claude Code e peça: \"Use a skill diretor-de-video...\""
else
  echo "Skills instaladas, mas falta instalar:"
  for m in "${MISSING[@]}"; do echo "  - $m"; done
  echo "Depois de instalar, reabra o terminal. Não precisa rodar o instalador de novo."
fi
exit 0
