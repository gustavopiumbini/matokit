<p align="center">
  <img src="docs/images/hero.jpg" alt="Matokit" width="100%">
</p>

<p align="center"><a href="README.md">English</a> · <b>Português</b></p>

# Matokit

**15 skills de vídeo para o Claude Code, por Matocki.**

Um conjunto **original** de skills para transformar o Claude Code num estúdio de vídeo:
você descreve o que quer, ele escreve o roteiro, gera os frames, **mostra pra você aprovar**
e só então renderiza o vídeo final — com som, legenda e exportação pronta pra postar.

> Feito para criadores, marcas e quem produz Reels/TikTok/YouTube toda semana e quer
> repetir um padrão de qualidade sem reexplicar tudo a cada vídeo.

## As 7 skills principais

| Skill | O que faz | Quando usar |
|---|---|---|
| **filme-epico** | Filme curto cinematográfico: partículas, luz, texto que se forma, trilha e impactos sincronizados | Abertura de marca, lançamento, teaser, manifesto |
| **produto-3d** | Produto em 3D girando com luz de estúdio (Blender), ou fallback 2.5D sem Blender | Mostrar peça/produto, drop, catálogo animado |
| **reels-motion** | Reel vertical com objeto que morfa, tipografia grande e legenda palavra a palavra | Conteúdo diário, opinião, bastidor com cara profissional |
| **corte-automatico** | Recebe vídeo bruto falado e devolve cortes limpos: tira silêncio, erro e respiro morto | Talking head, depoimento, aula, podcast curto |
| **clonar-estilo** | Estuda um vídeo de referência (frames, ritmo, cor, legenda) e recria o **estilo** com seu conteúdo | "Quero um vídeo nessa pegada" — sem copiar a obra de ninguém |
| **som-de-cinema** | Desenha o som: impactos, subidas, whooshes, silêncios dramáticos e mixagem | Dar peso a qualquer vídeo mudo ou sem graça |
| **remix** | Pega música/áudio/fala, acha BPM e tom, separa a voz e monta intro/subida/drop (funk, phonk, trap, house, lofi, slowed) com stems | Remix pra edit, trend ou vídeo cortado na batida |

## Skills de apoio (incluídas)

| Skill | Papel |
|---|---|
| **diretor-de-video** | Orquestra as outras: briefing, storyboard, aprovação por frames e entrega |
| **marca-e-estilo** | Perfil persistente da sua marca: cores, fontes, tom de voz, logo, regras |
| **roteiro-e-gancho** | Gancho de 3 segundos, estrutura enxuta e um único CTA |
| **legendas-animadas** | Legenda palavra a palavra, legível no celular, dentro das safe zones 9:16 |
| **exportacao-e-entrega** | Presets Reels/TikTok/YouTube, loudness −14 LUFS, capa e QC final |
| **beat-edit** | Edição hype cortada na batida: mapa de batidas, slam de palavra gigante, strobe seguro, slowed+reverb |
| **modo-campanha** | Campanha inteira de um brief validado: matriz ganchos × formatos × CTAs, cache de segmentos, manifesto |
| **formato-yap** | Talking-head com prints/provas surgindo ao redor sem cobrir o rosto, fonte e licença registradas |


## Assets incluídos (originais)

Tudo gerado por código dentro deste repo — nenhum arquivo de biblioteca paga ou de
terceiros. Use à vontade nos seus vídeos, inclusive comerciais.

- **350 sons** em `assets/sfx-library/` — 14 categorias (whoosh, impacto, riser, UI,
  teclado, glitch, câmera, dinheiro/jogo, natureza, cidade, animais, corpo,
  instrumentos, trailer), WAV 48 kHz com catálogo JSON/CSV e sync point.
- **54 materiais PBR** em `assets/materiais/` — diffuse/roughness/bump 512×512
  tileáveis (madeira, mármore, couro, denim, metais, carbono, concreto…) +
  `templates/blender_materiais.py` com os materiais e 8 estúdios de luz no Blender.
- **Extras** em `assets/extras/` — 16 LUTs `.cube`, drum kit com 808 em 10 notas,
  6 music beds em loop de 8 s e 8 overlays 1080×1920 (grão, vinheta, luz, safe-zone).
- Quer fotorealista CC0? `python3 scripts/fetch_cc0_assets.py --list` baixa, só
  quando você rodar, HDRIs/texturas da Poly Haven e sons Kenney, com manifesto.

## Requisitos

- **Claude Code** (plano pago — Pro ou Max) instalado e logado
- **Google Chrome** (ou Chromium) — renderiza os frames HTML
- **ffmpeg + ffprobe** no PATH — monta, corta e exporta o vídeo
  - macOS: `brew install ffmpeg` · Ubuntu/Debian: `sudo apt install ffmpeg`
  - Windows: `winget install Gyan.FFmpeg` (ou baixe em ffmpeg.org)
- **Python 3.10+** — roda os scripts utilitários de `scripts/`
- **Blender (opcional)** — só para a skill `produto-3d` em 3D de verdade.
  Sem Blender, ela usa o modo 2.5D (foto do produto + luz e movimento simulados).
- Opcional: `pip install librosa` para análise de BPM/tom da trilha (`scripts/bpm_key.py`)

Instalação detalhada: veja **[INSTALAR.md](INSTALAR.md)**.

## Como funciona: aprovação por frames

Nenhum render longo acontece sem você ver antes. O fluxo padrão é:

1. **Briefing** — você diz objetivo, duração, formato e onde vai postar.
2. **Roteiro curto** — gancho, falas/cenas e CTA, para você aprovar o texto.
3. **Frames de aprovação** — o Claude gera os frames-chave (início, meio, virada, final)
   e monta uma *contact sheet* (grade de imagens). Você aprova, pede ajuste ou troca a direção.
4. **Render** — só depois do "aprovado" ele renderiza frame a frame e monta com ffmpeg.
5. **Som + legenda** — efeitos sincronizados com os cortes e legenda palavra a palavra.
6. **QC + entrega** — confere loudness, safe zones, capa e exporta no preset certo.

Isso evita o erro clássico: esperar 10 minutos de render para descobrir que a cor,
o texto ou o enquadramento estavam errados.

## Prompts prontos para copiar

Cole no Claude Code dentro da pasta do seu projeto:

**Filme de marca (15s)**
```
Use a skill filme-epico. Quero um filme de 15s em 9:16 para a minha marca:
partículas douradas formam o nome da marca no final. Antes de renderizar,
me mostre os frames de aprovação (início, meio, formação do texto, frame final).
```

**Produto girando**
```
Use a skill produto-3d com a foto produto.png. Quero 8s em 9:16, fundo escuro,
luz de estúdio, giro lento de 360°. Me mostre 4 frames de aprovação antes do render.
```

**Reel falado com motion**
```
Use a skill reels-motion. Roteiro: [cole seu texto]. Legenda palavra a palavra,
tipografia grande, um CTA no fim: "segue pra parte 2". Aprove os frames comigo antes.
```

**Cortar vídeo bruto**
```
Use a skill corte-automatico no arquivo bruto.mp4. Tire silêncios e repetições,
mantenha minhas palavras exatamente como falei e me mostre a lista de cortes antes de exportar.
```

**Estilo de uma referência**
```
Use a skill clonar-estilo com o vídeo referencia.mp4. Extraia os frames, analise ritmo,
cor e legenda, e recrie esse estilo com o meu roteiro abaixo — sem copiar texto nem imagens dele.
```

**Som de cinema num vídeo mudo**
```
Use a skill som-de-cinema no arquivo final.mp4. Quero impacto na abertura, subida antes
da virada e silêncio de meio segundo antes do logo. Mixe em -14 LUFS.
```

**Remix de um vídeo que funcionou**
```
Use a skill remix no arquivo vencedor.mp4. Gere 3 variações: novo gancho nos 3 primeiros
segundos, ordem trocada das cenas do meio e capa nova. Mantenha a mesma duração.
```

## Estrutura do pack

```
matokit/
├── README.md              ← você está aqui
├── INSTALAR.md            ← passo a passo de instalação
├── install.sh             ← instalador macOS/Linux
├── install.ps1            ← instalador Windows (PowerShell)
├── skills/                ← copie para ~/.claude/skills (o instalador faz isso)
│   ├── filme-epico/  produto-3d/  reels-motion/  corte-automatico/
│   ├── clonar-estilo/  som-de-cinema/  remix/
│   └── diretor-de-video/  marca-e-estilo/  roteiro-e-gancho/
│       legendas-animadas/  exportacao-e-entrega/  beat-edit/
│       modo-campanha/  formato-yap/
├── scripts/               ← utilitários Python (só stdlib + ffmpeg)
│   ├── video_probe.py        informações do vídeo (duração, fps, streams)
│   ├── extract_frames.py     frames + contact sheet para aprovação
│   ├── detect_cuts.py        detecta cortes/cenas de um vídeo
│   ├── silence_report.py     mapa de silêncios para corte automático
│   ├── make_sfx.py           sintetiza ~22 efeitos sonoros WAV
│   ├── bpm_key.py            BPM e tom da trilha (librosa, se houver)
│   └── render_html_frames.py renderiza HTML em frames via Chrome headless
└── templates/
    ├── particle_film.html    partículas que formam texto (canvas)
    ├── motion_reel.html      objeto que morfa + legenda (canvas)
    └── blender_produto.py    cena Blender: produto, estúdio, câmera orbital
```

## Regras de ouro do pack

1. **Frame antes de render.** Sempre.
2. **Um CTA por vídeo.** Dois CTAs = zero CTA.
3. **Legenda dentro da safe zone.** Nada importante onde o app cobre com botões.
4. **Som é metade do vídeo.** Impacto no corte certo vale mais que efeito visual.
5. **Números só com prova.** Não invente métrica, preço ou resultado no roteiro.
6. **Estilo se estuda, obra não se copia.** Referência é direção, não molde.

## Compatibilidade: instalar skill avulsa

Cada skill é uma pasta autossuficiente (`SKILL.md` + referências opcionais) e pode
ser copiada sozinha para `~/.claude/skills/` — sem precisar do pack inteiro:

```bash
cp -R skills/beat-edit ~/.claude/skills/
```

Os scripts de `scripts/`
(check de ambiente, QC de vídeo e de legendas) são utilitários independentes:
rodam com Python 3.10+ e ffmpeg, sem depender das skills.

## Licença

Uso gratuito sob [MIT com Commons Clause](LICENSE), que vale para tudo aqui: skills, código, sons,
materiais, LUTs, overlays e loops.

- **Pode** usar em vídeos comerciais, anúncios e trabalhos para clientes, sem crédito. O que você cria é seu.
- **Não pode** vender o Matokit, nem os arquivos dele avulsos ou dentro de outro pack.

Origem de tudo em [NOTICE.md](NOTICE.md).
