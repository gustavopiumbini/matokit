---
name: formato-yap
description: Talking-head estilo "yap" — pessoa falando para a câmera enquanto textos, prints, logos e provas surgem ao redor sem cobrir o rosto, com trechos de tela+rosto e sons nos beats da fala. Use quando o usuário pedir vídeo falado com "prints aparecendo", "provas na tela", "texto ao redor", "reagindo a tela" ou explicação com evidências visuais.
---

# Formato Yap

A pessoa fala; a tela prova. Cada afirmação importante ganha um elemento
visual que **surge no beat da fala** — print, número, logo, manchete — sem
nunca cobrir o rosto de quem fala.

## Layout (9:16)

- Rosto no terço central, olhos na linha de 1/3 superior; elementos orbitam
  nas laterais e no terço inferior, fora da safe zone dos botões do app.
- Zona proibida: retângulo do rosto + margem de 8% — nenhum card entra ali.
- Cards com entrada rápida (scale 0.9→1.0 + fade, 6–8 frames), sombra suave,
  canto arredondado; saída só quando o assunto muda, não a cada frase.
- No máximo 2 cards visíveis por vez; o terceiro empurra o mais antigo para fora.

## Variações de plano

1. **Rosto cheio + cards** (padrão): explicação e opinião.
2. **Tela + rosto pequeno** (picture-in-picture no canto): demonstrar site/app/print grande.
3. **Só tela com voz**: no máximo 4–6 s, para o detalhe que precisa ser lido.
Alterne a cada mudança de assunto, não por relógio.

## Provas e prints (com registro)

Para cada prova visual, registre em `provas.json` antes de usar:
`arquivo`, `fonte` (URL/origem), `data`, `licenca` (própria/CC0/uso editorial
com crédito/autorizada) e `claim_que_sustenta`. Sem registro, o print não entra.
- Recorte só o trecho relevante; borre nome/foto de terceiros sem autorização.
- Número grande na tela só se a fonte estiver no registro — nada de métrica inventada.
- Logo de marca citada: uso nominativo/editorial, sem fingir endosso.

## Ritmo e som

- Transcreva com timestamps por palavra; cada card entra na palavra que o anuncia.
- Sons curtos nos beats: pop na entrada do card, clique no destaque, whoosh
  na troca de plano — sempre abaixo da voz (ducking ou −18 dB relativos).
- Corte respiros e repetições como na skill `corte-automatico`, mantendo os
  timestamps dos cards remapeados depois do corte.
- Legenda palavra a palavra no terço inferior, sem competir com os cards:
  se houver card embaixo, a legenda sobe para logo abaixo do rosto.

## QC

- [ ] Nenhum card cobrindo rosto/olhos em nenhum frame (contact sheet confere)
- [ ] Toda prova com fonte e licença em `provas.json`
- [ ] Card entra ≤3 frames depois da palavra que o anuncia
- [ ] Legenda legível e fora da safe zone; `scripts/qc_captions.py` sem erros
- [ ] Loudness −14 LUFS e voz sempre acima dos efeitos
