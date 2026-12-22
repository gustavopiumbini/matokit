# Produto 3D — Receitas e Checklist

Scripts bpy reutilizáveis, receitas por tipo de produto e QC detalhado. Complementa o `SKILL.md`. Todos os scripts rodam com `blender -b -P script.py` (headless) ou dentro do Blender (Scripting).

## 1. Esqueleto de cena (comece sempre daqui)

```python
import bpy, math
from mathutils import Vector

# --- limpa a cena ---
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for bloco in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    pass  # órfãos somem no próximo save/reload; ok para render

cena = bpy.context.scene
cena.unit_settings.system = 'METRIC'
cena.render.engine = 'BLENDER_EEVEE_NEXT'   # ou 'CYCLES'
cena.render.resolution_x = 1080
cena.render.resolution_y = 1920
cena.render.fps = 30
cena.frame_start, cena.frame_end = 1, 360   # 12s

# mundo neutro fraco (reflexos plausíveis sem lavar a cena)
mundo = bpy.data.worlds['World']
mundo.use_nodes = True
bg = mundo.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.9, 0.92, 0.95, 1)
bg.inputs[1].default_value = 0.35
```

## 2. Materiais PBR (função utilitária)

```python
def material(nome, cor, metallic=0.0, roughness=0.5, **extra):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*cor, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if 'alpha' in extra:
        bsdf.inputs['Alpha'].default_value = extra['alpha']
        m.surface_render_method = 'BLENDED'   # transparência no Eevee
    if 'emission' in extra:
        bsdf.inputs['Emission Color'].default_value = (*extra['emission'], 1)
        bsdf.inputs['Emission Strength'].default_value = extra.get('emission_forca', 3)
    if 'transmission' in extra:
        bsdf.inputs['Transmission Weight'].default_value = extra['transmission']
        bsdf.inputs['IOR'].default_value = extra.get('ior', 1.5)
    return m

# exemplos
plastico_fosco = material('plastico', (0.05, 0.05, 0.06), roughness=0.55)
aluminio       = material('aluminio', (0.78, 0.80, 0.82), metallic=1.0, roughness=0.42)
vidro          = material('vidro', (1, 1, 1), roughness=0.05, transmission=1.0)
led            = material('led', (0, 0, 0), emission=(0.2, 0.8, 1.0), emission_forca=5)
```

Cor em linear: hex da marca precisa converter sRGB→linear para bater no render. Atalho: `cor_linear = tuple(c ** 2.2 for c in cor_srgb)` aproxima bem; para cor crítica, amostre o render e ajuste.

## 3. Estúdio de luz (cyclorama + 3 pontos)

```python
def cyclorama(cor=(0.92, 0.93, 0.95), largura=6, altura=4, raio=1.2):
    # perfil em L com curva: chão -> arco -> parede
    import bmesh
    verts, faces = [], []
    perfil = [(2.5, 0), (raio, 0)]                       # (y, z) do chão
    for i in range(1, 9):                                # arco de 90°
        a = (i / 8) * math.pi / 2
        perfil.append((raio - raio * math.sin(a), raio - raio * math.cos(a)))
    perfil.append((0, altura))
    for (y, z) in perfil:
        verts += [(-largura/2, y, z), (largura/2, y, z)]
    for i in range(len(perfil) - 1):
        a, b = i * 2, i * 2 + 1
        faces.append((a, b, b + 2, a + 2))
    me = bpy.data.meshes.new('fundo')
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new('fundo', me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material('fundo', cor, roughness=0.95))
    for p in me.polygons: p.use_smooth = True
    return ob

def area_luz(nome, loc, energia, tamanho, alvo=(0, 0, 0.1), cor=(1, 1, 1)):
    dados = bpy.data.lights.new(nome, 'AREA')
    dados.energy = energia
    dados.shape = 'RECTANGLE'
    dados.size, dados.size_y = tamanho, tamanho * 0.7
    dados.color = cor
    ob = bpy.data.objects.new(nome, dados)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    direcao = Vector(alvo) - Vector(loc)
    ob.rotation_euler = direcao.to_track_quat('-Z', 'Y').to_euler()
    return ob

# produto de ~20cm na origem; ajuste energias pelo preview
area_luz('principal', (-0.9, -0.9, 1.1), 60, 1.2)          # 45° lateral/alta
area_luz('preenchimento', (1.0, -0.7, 0.5), 22, 1.4)       # ~40% da principal
area_luz('recorte', (0.3, 0.9, 1.2), 80, 0.8)              # atrás, desenha silhueta
```

Energia de Area light é em watts e escala com o tamanho da cena: produto em metros pede dezenas de watts; se modelar em centímetros (escala 100×), a luz precisa de ~10.000×. Mais um motivo para escala real.

### Luz por fundo

| Fundo | Principal | Preenchimento | Recorte | Mundo | Clima |
|-------|-----------|---------------|---------|-------|-------|
| Branco/claro e-commerce | forte, difusa | 50% | fraca | 0,5 | limpo, catálogo |
| Cinza suave | média | 40% | média | 0,35 | premium neutro |
| Escuro dramático | média, lateral dura | 15% | forte | 0,1 | lançamento, tech |
| Cor da marca | média | 40% | média (branca) | 0,3 | campanha |
| Transparente (alpha) | média | 40% | média | 0,35 | recorte p/ compor |

## 4. Receitas por tipo de produto

### 4.1 Garrafa/frasco (revolução)

Perfil (raio, altura) em metros, do centro da base ao topo; Screw 360°:

```python
def revolucao(nome, perfil, mat, segmentos=64):
    verts = [(r, 0, z) for (r, z) in perfil]
    arestas = [(i, i + 1) for i in range(len(perfil) - 1)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, arestas, [])
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new('giro', 'SCREW')
    mod.axis = 'Z'; mod.steps = segmentos; mod.render_steps = segmentos
    mod.use_smooth_shade = True
    ob.data.materials.append(mat)
    return ob

# garrafa de 500ml: base 3,3cm de raio, ombro, pescoço, boca
perfil = [(0, 0), (0.030, 0), (0.033, 0.004), (0.033, 0.130),
          (0.030, 0.155), (0.014, 0.175), (0.013, 0.195),
          (0.015, 0.198), (0.015, 0.210), (0, 0.210)]
garrafa = revolucao('corpo', perfil, plastico_fosco)
```

Vidro: perfil com parede dupla (sobe por fora, desce por dentro com 2mm de diferença) + transmission. Líquido: revolução interna até a altura do nível, material colorido com transmission parcial ou alpha 0,85.

### 4.2 Eletrônico/caixa (bevel + boolean)

```python
def caixa(nome, dims, loc, mat, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    ob = bpy.context.object
    ob.name = nome
    ob.dimensions = dims
    bpy.ops.object.transform_apply(scale=True)
    mod = ob.modifiers.new('bevel', 'BEVEL')
    mod.width = bevel; mod.segments = 4
    ob.data.materials.append(mat)
    return ob

def corte(alvo, cortador):
    mod = alvo.modifiers.new('corte', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cortador
    cortador.hide_render = True
```

Tela: caixa fina embutida com material escuro roughness 0,1 + emission leve se ligada. Botões: cilindros baixos com bevel. Portas (USB etc.): boolean com caixa arredondada pequena. Grade de som: textura de pontos com alpha/bump, não 200 furos booleanos.

### 4.3 Rótulo/arte aplicada

- **UV cilíndrica** no corpo de revolução: gere UV por ângulo/altura no script, ou use `bpy.ops.uv.cylinder_project()` com o objeto selecionado em modo edição.
- Arte como Image Texture → Base Color; roughness do rótulo 0,6–0,8 (papel) ou 0,25 (filme brilhante).
- Logo em relevo: importe SVG como curva, extrusão 0,0006, posicione tangente à superfície; ou decalque plano levemente curvado (Simple Deform > Bend).

### 4.4 Internos para explodida/raio-X

Modele internos simplificados mas reconhecíveis: bateria (caixa com rótulo), placa (caixa fina verde + chips = caixinhas), motor (cilindro + eixo), reservatório, molas (hélice via Screw em perfil deslocado). Cor saturada e distinta por peça — na explodida, cor é legenda.

## 5. Animações prontas

### 5.1 Giro 360° em loop

```python
def giro(ob, frames=300, voltas=1):
    ob.rotation_euler.z = 0
    ob.keyframe_insert('rotation_euler', frame=1)
    ob.rotation_euler.z = math.radians(360 * voltas)
    ob.keyframe_insert('rotation_euler', frame=frames + 1)
    # interpolação linear p/ velocidade constante e loop perfeito
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
```

Renderize frames 1..300 (o 301 é igual ao 1). Loop perfeito para página de produto.

### 5.2 Vista explodida

```python
def explodida(pecas, eixo='Z', distancia=0.06, f_ini=40, f_meio=110,
              f_volta=200, f_fim=270, stagger=6):
    """pecas: lista de (objeto, fator) — fator multiplica a distância
       conforme a posição da peça no eixo de montagem."""
    idx = 'XYZ'.index(eixo)
    for i, (ob, fator) in enumerate(pecas):
        base = ob.location[idx]
        for frame, pos in [(f_ini + i * stagger, base),
                           (f_meio + i * stagger, base + distancia * fator),
                           (f_volta - i * stagger, base + distancia * fator),
                           (f_fim - i * stagger, base)]:
            ob.location[idx] = pos
            ob.keyframe_insert('location', index=idx, frame=frame)
        ob.location[idx] = base
```

- Fator proporcional à altura da peça: tampa fator 2, corpo 0, base −1 etc. Peças não podem se cruzar no caminho.
- Linhas-guia: curvas finas (bevel 0,0004) no eixo, material cinza, aparecendo (alpha) só durante a explodida.
- Câmera afasta 15–25% durante a abertura para caber tudo; volta ao montar.

### 5.3 Raio-X (casca transparente)

Anime o alpha do material da casca de 1 → 0,15 (e roughness → 0,1) entre dois frames, com internos sempre opacos:

```python
bsdf = mat_casca.node_tree.nodes['Principled BSDF']
alpha = bsdf.inputs['Alpha']
alpha.default_value = 1.0
alpha.keyframe_insert('default_value', frame=40)
alpha.default_value = 0.15
alpha.keyframe_insert('default_value', frame=80)
```

Eevee: material com `surface_render_method = 'BLENDED'` e ordenação pode falhar em casca dupla — se falhar, use Cycles ou casca só com fresnel (transparente no centro, borda visível), que lê ainda mais "raio-X".

### 5.4 Câmera (órbita + foco)

```python
def camera(loc=(0.55, -0.85, 0.38), alvo=(0, 0, 0.11), lente=65):
    dados = bpy.data.cameras.new('cam')
    dados.lens = lente
    dados.dof.use_dof = True
    dados.dof.aperture_fstop = 5.6
    ob = bpy.data.objects.new('cam', dados)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    direcao = Vector(alvo) - Vector(loc)
    ob.rotation_euler = direcao.to_track_quat('-Z', 'Y').to_euler()
    dados.dof.focus_distance = direcao.length
    bpy.context.scene.camera = ob
    return ob
```

Órbita: parent da câmera num Empty na origem e gire o Empty (mais fácil que animar a câmera). Zoom de detalhe: anime `lens` 65 → 100 junto com aproximação, não só um dos dois.

## 6. Render: Eevee × Cycles

| Critério | Eevee | Cycles |
|----------|-------|--------|
| Tempo/frame 1080×1920 | 1–4s | 20–90s (256 amostras) |
| Vidro/líquido | aproximado | real |
| Sombra suave | boa | excelente |
| Metal/reflexo | precisa de probes/HDRI | natural |
| Uso | vídeo, iteração, fundo limpo | hero foto, vidro, premium |

Cycles sem ruído: amostras 256 + OpenImageDenoise; `light_threshold` 0,01; clamp indireto 3–5 para matar fireflies em metal/vidro. Renderize PNG 16-bit se for colorir depois.

## 7. Export GLB — checklist

- [ ] Escala aplicada (Ctrl+A em todos), origem na base, frente = −Y no Blender vira +Z no glTF
- [ ] Só Principled com mapas padrão; procedural complexo → bake de textura
- [ ] Texturas ≤ 2048px, embutidas; arquivo ≤ 10 MB
- [ ] Animação nomeada e testada (giro/explodida) no visualizador
- [ ] Tamanho real conferido no visualizador/AR (20cm = 20cm)

## 8. Checklist de QC completo

**Modelo**
- [ ] Proporções vs. medidas reais (±2%); silhueta reconhecível em 200px
- [ ] Bevel em todas as arestas visíveis; sem face invertida (normais)
- [ ] Rótulo/arte sem distorção em frente, 45° e lado
- [ ] Peças nomeadas; internos presentes se houver explodida/raio-X

**Material/luz**
- [ ] Cor amostrada do render bate com o hex da marca
- [ ] Metal reflete ambiente (não está preto); vidro tem espessura
- [ ] Sombra de contato suave; produto pousado, não flutuando
- [ ] Sem estouro branco no corpo (exceto highlight pontual)

**Animação**
- [ ] Um movimento principal; explodida sem cruzamento de peças
- [ ] Loop perfeito no giro (comparar frame 1 × último+1)
- [ ] Câmera sem tranco; produto dentro do quadro o tempo todo
- [ ] Permanências: explodida aberta ≥ 1s; frame final legível ≥ 1s

**Entrega**
- [ ] MP4 (CRF 16–18, yuv420p) + frames-chave aprovados
- [ ] Foto hero separada, se pedida (2000×2000 ou 1080×1350)
- [ ] GLB testado, se pedido
- [ ] Arquivo .blend + script salvos para ajustes futuros
