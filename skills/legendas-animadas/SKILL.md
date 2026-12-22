---
name: legendas-animadas
description: Cria legendas animadas palavra a palavra para vídeos verticais 9:16, com destaque na palavra falada, dentro das safe zones do Reels/TikTok/Shorts e legíveis no celular sem som. Use em qualquer vídeo falado, quando o usuário pedir legenda, ou para corrigir legenda cortada/escondida atrás dos botões do app.
---

# Legendas Animadas

Grande parte do público assiste sem som. Legenda boa não é enfeite: é o vídeo.

## Especificação padrão (1080×1920)
- **Blocos de 2–3 palavras**, trocando no ritmo da fala.
- **Palavra atual destacada** (cor da marca ou amarelo), resto em branco.
- Fonte sans pesada (ex.: Inter ExtraBold, Montserrat ExtraBold, Arial Black),
  tamanho ~64–80px, contorno ou sombra suave para ler sobre qualquer fundo.
- Caixa alta só no gancho/capa; na legenda, frase normal lê mais rápido.
- Máximo de 2 linhas; se não cabe, o bloco está longo demais.

## Safe zones 9:16 (1080×1920)
Não coloque texto importante nestas áreas — o app cobre:
- **Topo:** primeiros ~220px (nome do perfil, busca).
- **Base:** últimos ~420px (legenda do post, botões, barra de progresso).
- **Lateral direita:** ~140px a partir da borda (curtir, comentar, compartilhar).

Zona segura para legenda: centralizada, entre **y=1050 e y=1450** aprox.
Rosto não pode ficar atrás da legenda: desloque o enquadramento ou a legenda.

## Fluxo
1. Transcreva o áudio com timestamps por palavra (Whisper local, se houver;
   senão, alinhe manualmente a partir do roteiro aprovado).
2. Compare a transcrição com o roteiro: palavra errada em nome/preço é inaceitável.
3. Gere a legenda como ASS (libass via ffmpeg) ou desenhe no HTML/canvas do
   template, conforme a skill visual em uso.
4. Renderize 3 frames de teste (início, meio, fim) e confira legibilidade
   em tamanho de celular antes do render completo.

## Exemplo ASS (trecho)
```
[Script Info]
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Style: Padrao,Inter,72,&H00FFFFFF,&H0000D7FF,&H80000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,480,1
[Events]
Dialogue: 0,0:00:00.00,0:00:00.60,Padrao,,0,0,0,,{\c&H00D7FF&}Em 2024{\c&HFFFFFF&} eu parei
```
(MarginV=480 mantém a legenda acima da área coberta pelo app.)

Queimar com ffmpeg:
```bash
ffmpeg -i video.mp4 -vf "subtitles=legenda.ass" -c:a copy video-legendado.mp4
```

## Regras
- Legenda acompanha a fala real, não o roteiro idealizado.
- Não traduza gíria nem corrija o jeito de falar do dono no texto da legenda.
- Nome de marca, preço e número: confira caractere por caractere.
- Se o vídeo também vai para YouTube, entregue um `.srt` ao lado do MP4.
