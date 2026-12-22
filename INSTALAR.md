# Como instalar o Matokit

Tempo estimado: 5 minutos. Você só instala uma vez; depois é só chamar as skills
pelo nome dentro do Claude Code.

## 1. Pré-requisitos

| Item | Para quê | Como obter |
|---|---|---|
| Claude Code (plano pago) | Roda as skills | claude.ai → Claude Code; instale e faça login |
| Google Chrome | Renderiza frames HTML | google.com/chrome |
| ffmpeg + ffprobe | Monta/corta/exporta vídeo | ver comandos abaixo |
| Python 3.10+ | Scripts utilitários | python.org |
| Blender (opcional) | Skill `produto-3d` em 3D real | blender.org |

Instalar o ffmpeg:

```bash
# macOS (Homebrew)
brew install ffmpeg

# Ubuntu / Debian
sudo apt update && sudo apt install ffmpeg

# Windows (PowerShell, winget)
winget install Gyan.FFmpeg
```

Confira se funcionou: `ffmpeg -version` e `python3 --version`
(no Windows, `python --version`).

## 2. Instalar as skills

### Automático (recomendado)

**macOS / Linux**, dentro da pasta do pack:

```bash
chmod +x install.sh
./install.sh
```

**Windows** (PowerShell), dentro da pasta do pack:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

O instalador:
- copia cada pasta de `skills/` para `~/.claude/skills/`
  (Windows: `%USERPROFILE%\.claude\skills\`);
- se uma skill já existir lá, faz **backup** dela antes
  (`nome.backup-AAAAMMDD-HHMMSS`) — nada é apagado;
- verifica ffmpeg, ffprobe, Python, Chrome e Blender e **lista o que falta**,
  sem abortar a instalação por causa disso.

### Manual

Copie as pastas de `skills/` para:

- macOS/Linux: `~/.claude/skills/`
- Windows: `C:\Users\<seu-usuario>\.claude\skills\`

Crie a pasta `skills` se ela ainda não existir.

## 3. Testar

Abra o Claude Code numa pasta qualquer e peça:

```
Quais skills de vídeo você tem disponíveis? Liste e explique em uma linha cada uma.
```

Depois, um teste rápido de ponta a ponta (sem render longo):

```
Use a skill diretor-de-video. Quero um Reel de 20s sobre [seu tema].
Monte o briefing e o storyboard em texto, e pare antes de renderizar.
```

Se ele responder com briefing + storyboard e pedir sua aprovação, está tudo funcionando.

## 4. Scripts utilitários (opcional, mas úteis)

Os scripts de `scripts/` rodam sozinhos, só com Python + ffmpeg:

```bash
python3 scripts/video_probe.py meu-video.mp4
python3 scripts/extract_frames.py meu-video.mp4 --count 12 --sheet
python3 scripts/detect_cuts.py referencia.mp4
python3 scripts/silence_report.py bruto.mp4
python3 scripts/make_sfx.py --out sfx/
python3 scripts/bpm_key.py trilha.mp3        # precisa: pip install librosa
python3 scripts/render_html_frames.py templates/particle_film.html --frames 90 --out frames/
```

Cada script aceita `--help`.

## Problemas comuns

- **"ffmpeg não encontrado"** — instale (passo 1) e reabra o terminal.
  No Windows, feche e abra o PowerShell depois do `winget install`.
- **Chrome não encontrado** — instale o Google Chrome; Chromium também serve.
  Se estiver num caminho fora do padrão, defina a variável `CHROME_BIN`
  apontando para o executável.
- **Skill não aparece no Claude Code** — confira se a pasta ficou em
  `~/.claude/skills/<nome>/SKILL.md` (e não aninhada tipo
  `skills/skills/<nome>`). Reinicie o Claude Code depois de instalar.
- **Blender ausente** — tudo bem: só a `produto-3d` muda para o modo 2.5D.
- **Permissão no macOS/Linux** — rode `chmod +x install.sh` uma vez.

## Atualizar o pack

Rode o instalador de novo com a versão nova: ele faz backup das skills atuais
antes de sobrescrever, então você nunca perde uma versão que funcionava.
