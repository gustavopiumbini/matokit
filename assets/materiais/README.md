# Materiais PBR procedurais

Biblioteca de materiais 3D deste pack: **54 materiais**, cada um com
`diffuse.png`, `roughness.png` e `bump.png` em 512×512, mais o manifesto
`materials.json` (nome, categoria, cores, `metallic`, `roughness` base,
`transmission`, escala de textura e uso sugerido).

## Origem e licença

**MIT com Commons Clause** (ver [`LICENSE`](../../LICENSE)). Todas as texturas foram geradas proceduralmente para este pack
por [`scripts/make_materials.py`](../../scripts/make_materials.py), usando só
numpy + Pillow: ruído espectral periódico, padrões analíticos (veios de
mármore, trama de tecido, tijolos, fibra de carbono…) e hashes de células.
Nenhum arquivo de terceiros foi baixado, copiado ou derivado. Pode usar
em vídeos e imagens comerciais, sem atribuição. Não pode vender as texturas.

As texturas são **tileáveis** (a borda direita continua na esquerda e a
inferior na superior) porque todos os padrões têm período inteiro no domínio
da textura. A geração é determinística: rodar o script de novo produz os
mesmos arquivos.

Para regenerar ou mudar o tamanho:

```bash
python3 scripts/make_materials.py                 # tudo, 512×512
python3 scripts/make_materials.py --size 1024     # texturas maiores
python3 scripts/make_materials.py --only marmore-branco,couro-preto
```

## O que tem aqui

Madeiras (clara, escura, nogueira, bambu), mármores (branco, preto, verde,
rosa), granito, ardósia, pedra, concretos, tijolos, azulejo, terrazzo,
couros, camurça, denim, linho, algodão, veludo, cetim, tweed, feltro, palha,
aço/ouro/cobre escovados, latão, titânio, alumínio anodizado, zinco
galvanizado, ferrugem, aço corten, fibra de carbono, plásticos fosco e
brilhante, acrílico, borracha, espuma, vinil, papéis, cortiça, cerâmicas,
vidro fosco, areia, grama sintética e neve/gelo.

## Como usar no Blender

O jeito rápido é o template que acompanha o pack — ele lê o
`materials.json`, cria todos os materiais como Principled BSDF (com as
texturas ligadas em diffuse/roughness/bump) e monta um estúdio de luz:

```bash
blender --background --python templates/blender_materiais.py -- --studio preto-dramatico
```

Estúdios disponíveis: `preto-dramatico`, `branco-ecommerce`, `janela-suave`,
`neon`, `por-do-sol`, `tres-pontos`, `fundo-colorido` e `contraluz`.
Use `--sem-texturas` para criar os materiais só com parâmetros (cor,
metallic, roughness) e `--materiais <pasta>` se a biblioteca estiver em
outro lugar.

Dentro do Blender (aba Scripting) ou de outro script:

```python
import blender_materiais as bm
bm.create_all_materials()
bm.studio_neon()
bm.apply_material(bpy.context.active_object, "ouro-escovado")
```

Manualmente: crie um material com Principled BSDF, ligue `diffuse.png` em
Base Color (sRGB), `roughness.png` em Roughness (Non-Color) e `bump.png`
num nó Bump → Normal (Non-Color), com um nó Mapping na escala indicada em
`texture_scale` no `materials.json`. Objetos precisam de UV; para produtos
sem UV decente, use coordenadas Object/Box no nó de textura.

## Quer fotorrealismo de verdade?

Textura procedural resolve fundo, superfície e produto estilizado, mas para
close-up fotorrealista o caminho é biblioteca CC0 fotografada/escaneada.
Estes arquivos **não** vêm neste pack — baixe direto da fonte e confira a
licença de cada item:

- **Poly Haven** — <https://polyhaven.com/textures> — texturas PBR CC0
  (diffuse, roughness, normal, displacement) em até 8K, sem conta.
- **ambientCG** — <https://ambientcg.com> — milhares de materiais CC0 com
  mapas completos, busca por categoria e download direto.

Dica de fluxo: monte a cena com os materiais daqui (rápidos, leves,
tileáveis) e troque só o material do herói do close por um CC0 fotorealista
dessas bibliotecas, mantendo o mesmo nome de material para não quebrar a
cena.
