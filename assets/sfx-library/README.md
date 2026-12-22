# Biblioteca de sons — 100% sintetizada

350 efeitos sonoros em WAV **48 kHz, mono, 16-bit**, organizados em 14
categorias de 25 sons cada. Nenhum arquivo foi baixado, gravado ou copiado de
terceiros: todos foram **gerados por código** (osciladores, ruído filtrado,
FM, Karplus-Strong e envelopes) pelo script
[`scripts/make_sfx_library.py`](../../scripts/make_sfx_library.py), com seed
determinística por arquivo — rodar o script de novo reproduz os mesmos sons.

## Licença

Sons e script seguem a licença do repositório, **MIT com Commons Clause** (ver
[`LICENSE`](../../LICENSE)): use, modifique e venda vídeos com eles, inclusive em
trabalho para cliente, sem atribuição obrigatória. Não pode vender os sons.

> Sons de animais, voz/corpo e instrumentos são **sintéticos e estilizados**
> (nenhuma voz ou gravação real) — servem como efeito de vídeo, não como
> registro fiel da fonte.

## Categorias

| Categoria | Conteúdo |
|---|---|
| `transicoes-whoosh` | whoosh/swoosh rápido, lento, reverso, zoom, papel, água, fogo |
| `impactos` | boom, soco, porta, madeira, metal, vidro, gelo, estrondo |
| `risers-e-quedas` | subidas de ruído/tom/tensão, quedas, alarmes, riser de trailer |
| `interface-ui` | pop, clique, blip, notificação, sucesso, erro, ding |
| `teclado-e-mouse` | teclas mecânicas/suaves, espaço, enter, cliques, digitação em rajada |
| `digital-e-glitch` | glitch, estática, zap, chirps de dados, modem sintético, teleporte |
| `camera-e-foto` | obturadores, rajada, flash, foco, timer, filme, polaroid |
| `dinheiro-e-jogo` | moeda, caixa registradora, jackpot, level up, power-up, vitória |
| `natureza-e-ambiente` | vento, chuva, trovão, onda, rio, fogueira, floresta, grilos |
| `cidade-e-transporte` | carro/moto passando, buzina, sirene, trem, metrô, trânsito |
| `animais` | pássaros, coruja, gato, cachorro, sapo, abelha, galope (sintéticos) |
| `voz-e-corpo` | coração, respiração, assobio, palmas, passos, risada (sintéticos) |
| `musica-e-instrumentos` | piano (8 notas + acorde), violão, baixo/808, bateria, pads, stinger |
| `cinema-e-trailer` | braam, drone, hit, riser, gongo, coro sintético, relógio de tensão |

## Catálogo

- [`catalog.json`](catalog.json) e [`catalog.csv`](catalog.csv): um registro por
  som com `arquivo`, `categoria`, `duracao_s`, `sync_point_s` (instante do
  ataque/pique principal — alinhe esse ponto ao corte/revelação),
  `uso_sugerido`, `nivel_pico_dbfs`, taxa/canais/bits, origem e licença.

## Como usar na edição

1. Escolha pelo catálogo (ou peça ao Claude: "usa um whoosh da biblioteca no
   corte dos 4s, alinhando o sync point").
2. Posicione o arquivo de modo que `sync_point_s` caia no frame do evento:
   `inicio = tempo_do_evento - sync_point_s`.
3. Níveis já vêm normalizados por tipo (impactos perto de −1 dBFS, ambientes
   perto de −6 dBFS); ajuste fino com ducking sob a voz — ver skill
   `som-de-cinema`.

Exemplo com ffmpeg (whoosh entrando para o corte em 4,0 s, sync em 0,33 s):

```sh
ffmpeg -i video.mp4 -i assets/sfx-library/transicoes-whoosh/whoosh-medio.wav \
  -filter_complex "[1]adelay=3670|3670[sfx];[0:a][sfx]amix=inputs=2:duration=first[a]" \
  -map 0:v -map "[a]" -c:v copy saida.mp4
```

## Regenerar / expandir

```sh
python3 scripts/make_sfx_library.py                 # tudo (350 sons, ~42 MB)
python3 scripts/make_sfx_library.py --only impactos # uma categoria
```

Requer `numpy`; `scipy` melhora os filtros quando presente, mas não é
obrigatório. Para criar variações novas, adicione receitas nas funções
`cat_*` do script — o catálogo é regenerado junto.
