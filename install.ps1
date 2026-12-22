# Instalador do Matokit, skills de vídeo para Claude Code (Windows / PowerShell)
# - Copia skills\* para %USERPROFILE%\.claude\skills (com backup se já existir)
# - Verifica ffmpeg/ffprobe/python/Chrome/Blender e lista o que falta
# - Nunca aborta por falta de dependência: instala o que dá e avisa o resto.
# Uso:  powershell -ExecutionPolicy Bypass -File .\install.ps1

$ErrorActionPreference = "Continue"

$PackDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SrcDir  = Join-Path $PackDir "skills"
if ($env:CLAUDE_SKILLS_DIR) { $DestDir = $env:CLAUDE_SKILLS_DIR }
else { $DestDir = Join-Path $env:USERPROFILE ".claude\skills" }
$Stamp   = Get-Date -Format "yyyyMMdd-HHmmss"
$Missing = @()

Write-Host "== Matokit - instalador =="
Write-Host "Origem : $SrcDir"
Write-Host "Destino: $DestDir"
Write-Host ""

if (-not (Test-Path $SrcDir)) {
    Write-Host "ERRO: pasta skills\ nao encontrada ao lado do instalador."
    Write-Host "Rode o install.ps1 de dentro da pasta do pack descompactado."
    exit 1
}

New-Item -ItemType Directory -Force -Path $DestDir | Out-Null

$installed = 0
foreach ($skill in Get-ChildItem -Path $SrcDir -Directory) {
    $name = $skill.Name
    if (-not (Test-Path (Join-Path $skill.FullName "SKILL.md"))) {
        Write-Host "  ! $name`: sem SKILL.md, pulando."
        continue
    }
    $target = Join-Path $DestDir $name
    if (Test-Path $target) {
        $backup = "$target.backup-$Stamp"
        Move-Item $target $backup
        Write-Host "  ~ $name ja existia -> backup em $backup"
    }
    Copy-Item $skill.FullName $target -Recurse
    Write-Host "  + $name instalada"
    $installed++
}

Write-Host ""
Write-Host "$installed skill(s) instalada(s) em $DestDir"
Write-Host ""
Write-Host "== Verificando dependencias =="

function Check-Cmd($label, $cmd, $hint) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "  OK      $label ($($found.Source))"
    } else {
        Write-Host "  FALTA   $label - $hint"
        $script:Missing += "$label`: $hint"
    }
}

Check-Cmd "ffmpeg"  "ffmpeg"  "winget install Gyan.FFmpeg"
Check-Cmd "ffprobe" "ffprobe" "vem junto com o ffmpeg"

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python3 -ErrorAction SilentlyContinue }
if ($python) {
    Write-Host "  OK      python ($($python.Source))"
} else {
    Write-Host "  FALTA   python - instale em python.org (3.10+) marcando 'Add to PATH'"
    $Missing += "python: instale em python.org"
}

$chromePaths = @(
    $env:CHROME_BIN,
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
) | Where-Object { $_ }
$chrome = $chromePaths | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) {
    $cmd = Get-Command chrome -ErrorAction SilentlyContinue
    if ($cmd) { $chrome = $cmd.Source }
}
if ($chrome) {
    Write-Host "  OK      Chrome ($chrome)"
} else {
    Write-Host "  FALTA   Chrome - instale em google.com/chrome"
    $Missing += "Chrome: instale em google.com/chrome"
}

$blender = Get-Command blender -ErrorAction SilentlyContinue
if ($blender) {
    Write-Host "  OK      Blender (opcional, para produto-3d)"
} else {
    Write-Host "  opcional Blender nao encontrado - produto-3d usara o modo 2.5D."
    Write-Host "           Para 3D real: blender.org"
}

Write-Host ""
if ($Missing.Count -eq 0) {
    Write-Host "Tudo pronto. Abra o Claude Code e peca: 'Use a skill diretor-de-video...'"
} else {
    Write-Host "Skills instaladas, mas falta instalar:"
    foreach ($m in $Missing) { Write-Host "  - $m" }
    Write-Host "Depois de instalar, feche e reabra o PowerShell. Nao precisa rodar o instalador de novo."
}
exit 0
