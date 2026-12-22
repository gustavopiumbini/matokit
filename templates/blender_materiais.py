"""Materiais PBR procedurais + estúdios de luz para Blender.

Uso dentro do Blender (Scripting > Open > Run Script) ou por linha de comando:

    blender --background --python templates/blender_materiais.py -- \
        --studio preto-dramatico
    blender --background arquivo.blend --python templates/blender_materiais.py -- \
        --studio janela-suave --sem-texturas

Também pode ser importado de outro script executado no Blender:

    import blender_materiais as bm
    bm.create_all_materials()
    bm.studio_neon()
    obj.data.materials.append(bpy.data.materials["ouro-escovado"])

Lê assets/materiais/materials.json (relativo a este template) e monta cada
material como Principled BSDF com diffuse/roughness/bump quando os PNGs
existem; sem PNGs, usa só os parâmetros (cor, metallic, roughness etc.).
As texturas são tileáveis (geradas por scripts/make_materials.py).
"""

from __future__ import annotations

import json
import math
import os
import sys

try:
    import bpy
    from mathutils import Vector
except ImportError:  # fora do Blender: permite py_compile/inspeção
    bpy = None
    Vector = None


PACK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MATERIALS_DIR = os.path.join(PACK_ROOT, "assets", "materiais")
STUDIO_COLLECTION = "Estudio"


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def hex_to_rgba(value: str, alpha: float = 1.0):
    value = value.lstrip("#")
    rgb = [int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    # sRGB -> linear aproximado, como o Blender espera em sockets de cor
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return (*linear, alpha)


def set_input(node, names, value):
    """Define a primeira entrada existente entre `names` (compat. 3.x/4.x)."""
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            socket.default_value = value
            return True
    return False


def load_manifest(materials_dir: str = DEFAULT_MATERIALS_DIR) -> dict:
    path = os.path.join(materials_dir, "materials.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Materiais
# ---------------------------------------------------------------------------

def create_material(spec: dict, materials_dir: str = DEFAULT_MATERIALS_DIR,
                    use_textures: bool = True):
    """Cria (ou substitui) um material Principled BSDF a partir do manifesto."""
    slug = spec["slug"]
    old = bpy.data.materials.get(slug)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=slug)
    mat.use_nodes = True
    mat["nome"] = spec.get("nome", slug)
    mat["categoria"] = spec.get("categoria", "")
    mat["uso_sugerido"] = spec.get("uso_sugerido", "")
    mat["licenca"] = "MIT + Commons Clause (procedural, ver assets/materiais/README.md)"

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")

    set_input(principled, ["Base Color"], hex_to_rgba(spec["cor_base"], spec.get("alpha", 1.0)))
    set_input(principled, ["Metallic"], float(spec.get("metallic", 0.0)))
    set_input(principled, ["Roughness"], float(spec.get("roughness", 0.5)))
    set_input(principled, ["Alpha"], float(spec.get("alpha", 1.0)))
    transmission = float(spec.get("transmission", 0.0))
    if transmission > 0:
        set_input(principled, ["Transmission Weight", "Transmission"], transmission)
        set_input(principled, ["IOR"], 1.45)
    if spec.get("alpha", 1.0) < 1.0 or transmission > 0:
        # Blender 4.2+: método de superfície; versões antigas usam blend_method
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    if not use_textures:
        return mat

    textures = spec.get("texturas", {})
    paths = {kind: os.path.join(materials_dir, rel) for kind, rel in textures.items()}
    if not any(os.path.isfile(p) for p in paths.values()):
        return mat

    texcoord = nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-900, 0)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-720, 0)
    scale = float(spec.get("texture_scale", 1.0))
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])

    def add_image(kind, y, colorspace):
        path = paths.get(kind)
        if not path or not os.path.isfile(path):
            return None
        node = nodes.new("ShaderNodeTexImage")
        node.location = (-520, y)
        node.image = bpy.data.images.load(path, check_existing=True)
        node.image.colorspace_settings.name = colorspace
        node.extension = "REPEAT"  # texturas tileáveis
        links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    diffuse = add_image("diffuse", 220, "sRGB")
    if diffuse is not None:
        links.new(diffuse.outputs["Color"], principled.inputs["Base Color"])

    roughness = add_image("roughness", -40, "Non-Color")
    if roughness is not None:
        links.new(roughness.outputs["Color"], principled.inputs["Roughness"])

    bump_img = add_image("bump", -300, "Non-Color")
    if bump_img is not None:
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-280, -300)
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.02
        links.new(bump_img.outputs["Color"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], principled.inputs["Normal"])

    return mat


def create_all_materials(materials_dir: str = DEFAULT_MATERIALS_DIR,
                         use_textures: bool = True) -> list:
    """Cria todos os materiais do manifesto. Retorna a lista de materiais."""
    manifest = load_manifest(materials_dir)
    created = [create_material(spec, materials_dir, use_textures)
               for spec in manifest["materiais"]]
    print(f"[materiais] {len(created)} materiais criados "
          f"({'com' if use_textures else 'sem'} texturas)")
    return created


def apply_material(obj, slug: str):
    """Aplica um material já criado a um objeto (cria slot se preciso)."""
    mat = bpy.data.materials.get(slug)
    if mat is None:
        raise KeyError(f"material '{slug}' não existe; rode create_all_materials() antes")
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return mat


# ---------------------------------------------------------------------------
# Estúdios de luz
# ---------------------------------------------------------------------------

def _collection():
    col = bpy.data.collections.get(STUDIO_COLLECTION)
    if col is None:
        col = bpy.data.collections.new(STUDIO_COLLECTION)
        bpy.context.scene.collection.children.link(col)
    return col


def clear_studio():
    """Remove objetos de estúdios anteriores (coleção 'Estudio')."""
    col = bpy.data.collections.get(STUDIO_COLLECTION)
    if col is None:
        return
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def _link(obj):
    _collection().objects.link(obj)
    return obj


def _set_world(color, strength=1.0):
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength


def _plain_material(name, color, roughness=0.9, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    principled = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_input(principled, ["Base Color"], (*color, 1.0))
    set_input(principled, ["Roughness"], roughness)
    if emission is not None:
        set_input(principled, ["Emission Color", "Emission"], (*emission, 1.0))
        set_input(principled, ["Emission Strength"], emission_strength)
    return mat


def add_backdrop(color=(0.02, 0.02, 0.02), width=14.0, depth=10.0, height=7.0,
                 name="Fundo infinito"):
    """Fundo infinito curvo (chão que sobe em curva), centrado na origem."""
    # Perfil: chão reto, quarto de círculo, parede reta. Extrudado em x.
    radius = 2.2
    profile = [(-depth / 2, 0.0), (depth / 2 - radius, 0.0)]
    steps = 14
    for i in range(1, steps):
        a = (i / steps) * (math.pi / 2)
        profile.append((depth / 2 - radius + radius * math.sin(a),
                        radius - radius * math.cos(a)))
    profile.append((depth / 2, height))
    verts, faces = [], []
    for y, z in profile:
        verts.append((-width / 2, y, z))
        verts.append((width / 2, y, z))
    for i in range(len(profile) - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2
        faces.append((a, b, c, d))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # UV simples para aceitar materiais do pack no fundo
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        v = verts[loop.vertex_index]
        uv.data[loop.index].uv = ((v[0] / width) + 0.5, (v[1] / depth) + 0.5)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(_plain_material(f"{name} (material)", color))
    return _link(obj)


def add_light(name, light_type, location, energy, color=(1.0, 1.0, 1.0),
              size=2.0, target=(0.0, 0.0, 0.8), angle=None):
    data = bpy.data.lights.new(name, type=light_type)
    data.energy = energy
    data.color = color
    if light_type == "AREA":
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size * 0.66
    if light_type == "SUN" and angle is not None:
        data.angle = angle
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return _link(obj)


def _finish(studio_name):
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    print(f"[estudio] {studio_name} pronto (coleção '{STUDIO_COLLECTION}')")
    return _collection()


def studio_preto_dramatico():
    """Fundo preto, luz principal dura lateral e recorte frio atrás."""
    clear_studio()
    _set_world((0.0, 0.0, 0.0), 0.15)
    add_backdrop((0.008, 0.008, 0.01))
    add_light("Principal", "AREA", (-3.2, -3.4, 3.6), 900, (1.0, 0.96, 0.9), size=1.6)
    add_light("Recorte", "AREA", (3.4, 2.6, 3.2), 1100, (0.75, 0.85, 1.0), size=1.2)
    add_light("Preenchimento fraco", "POINT", (2.6, -3.0, 1.2), 25, (1.0, 1.0, 1.0))
    return _finish("preto dramático")


def studio_branco_ecommerce():
    """Fundo branco limpo, luz difusa dos dois lados (foto de produto)."""
    clear_studio()
    _set_world((1.0, 1.0, 1.0), 0.65)
    add_backdrop((0.92, 0.92, 0.92))
    add_light("Principal", "AREA", (-3.4, -3.2, 4.0), 850, size=3.4)
    add_light("Preenchimento", "AREA", (3.4, -3.0, 2.6), 520, size=3.4)
    add_light("Topo", "AREA", (0.0, 0.6, 5.2), 420, size=3.0)
    return _finish("branco e-commerce")


def studio_janela_suave():
    """Uma janela grande à esquerda, luz natural suave e sombra macia."""
    clear_studio()
    _set_world((0.75, 0.82, 0.9), 0.35)
    add_backdrop((0.62, 0.60, 0.56))
    add_light("Janela", "AREA", (-4.6, -1.4, 2.8), 1250, (1.0, 0.97, 0.9), size=4.2)
    add_light("Rebatedor", "AREA", (3.8, -2.2, 1.6), 130, (0.95, 0.97, 1.0), size=3.0)
    return _finish("janela suave")


def studio_neon():
    """Fundo escuro com neon rosa e ciano dos lados (streetwear/clipe)."""
    clear_studio()
    _set_world((0.01, 0.005, 0.03), 0.25)
    add_backdrop((0.012, 0.01, 0.025))
    add_light("Neon rosa", "AREA", (-3.8, -0.6, 2.2), 950, (1.0, 0.12, 0.55), size=2.6)
    add_light("Neon ciano", "AREA", (3.8, -0.6, 2.2), 950, (0.05, 0.75, 1.0), size=2.6)
    add_light("Frente suave", "AREA", (0.0, -4.4, 2.4), 180, (0.9, 0.92, 1.0), size=2.4)
    return _finish("neon")


def studio_por_do_sol():
    """Sol baixo alaranjado, céu quente e contraluz dourada."""
    clear_studio()
    _set_world((0.98, 0.55, 0.28), 0.5)
    add_backdrop((0.42, 0.30, 0.24))
    add_light("Sol", "SUN", (-4.5, 3.8, 1.6), 4.2, (1.0, 0.55, 0.25), angle=0.06)
    add_light("Céu frontal", "AREA", (0.5, -4.2, 3.0), 260, (0.65, 0.72, 0.95), size=3.6)
    add_light("Brilho dourado", "POINT", (2.8, 2.8, 2.0), 90, (1.0, 0.7, 0.35))
    return _finish("pôr-do-sol")


def studio_tres_pontos():
    """Clássico: principal, preenchimento e contraluz equilibrados."""
    clear_studio()
    _set_world((0.18, 0.18, 0.2), 0.4)
    add_backdrop((0.16, 0.16, 0.18))
    add_light("Principal", "AREA", (-3.4, -3.6, 3.8), 900, size=2.6)
    add_light("Preenchimento", "AREA", (3.6, -3.2, 2.0), 340, size=2.8)
    add_light("Contraluz", "AREA", (0.4, 3.4, 3.6), 800, (0.9, 0.95, 1.0), size=1.8)
    return _finish("estúdio 3 pontos")


def studio_fundo_colorido(color=(0.55, 0.08, 0.1)):
    """Fundo infinito colorido (padrão vermelho editorial) com luz limpa."""
    clear_studio()
    _set_world(color, 0.35)
    add_backdrop(color)
    add_light("Principal", "AREA", (-3.2, -3.6, 4.0), 950, size=2.8)
    add_light("Preenchimento", "AREA", (3.4, -3.0, 2.2), 380, size=2.8)
    add_light("Recorte", "AREA", (0.0, 3.2, 3.4), 650, size=1.6)
    return _finish("fundo infinito colorido")


def studio_contraluz():
    """Silhueta: luz forte atrás, frente quase sem luz (revelação dramática)."""
    clear_studio()
    _set_world((0.02, 0.02, 0.03), 0.2)
    add_backdrop((0.03, 0.03, 0.04))
    add_light("Contraluz forte", "AREA", (0.0, 3.8, 3.0), 1800, (1.0, 0.97, 0.92), size=2.2)
    add_light("Borda esquerda", "AREA", (-3.6, 2.4, 2.0), 700, (0.8, 0.88, 1.0), size=1.4)
    add_light("Borda direita", "AREA", (3.6, 2.4, 2.0), 700, (1.0, 0.9, 0.8), size=1.4)
    add_light("Frente mínima", "POINT", (0.0, -4.0, 1.6), 12, (1.0, 1.0, 1.0))
    return _finish("contraluz")


ESTUDIOS = {
    "preto-dramatico": studio_preto_dramatico,
    "branco-ecommerce": studio_branco_ecommerce,
    "janela-suave": studio_janela_suave,
    "neon": studio_neon,
    "por-do-sol": studio_por_do_sol,
    "tres-pontos": studio_tres_pontos,
    "fundo-colorido": studio_fundo_colorido,
    "contraluz": studio_contraluz,
}


def build_studio(name: str):
    if name not in ESTUDIOS:
        raise ValueError(f"estúdio desconhecido: {name}. Opções: {', '.join(ESTUDIOS)}")
    return ESTUDIOS[name]()


# ---------------------------------------------------------------------------
# Execução direta
# ---------------------------------------------------------------------------

def _parse_args(argv):
    studio = "preto-dramatico"
    use_textures = True
    materials_dir = DEFAULT_MATERIALS_DIR
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--studio" and i + 1 < len(argv):
            studio = argv[i + 1]
            i += 2
        elif arg == "--sem-texturas":
            use_textures = False
            i += 1
        elif arg == "--materiais" and i + 1 < len(argv):
            materials_dir = argv[i + 1]
            i += 2
        elif arg == "--listar":
            print("Estúdios:", ", ".join(ESTUDIOS))
            return None
        else:
            i += 1
    return studio, use_textures, materials_dir


def main():
    if bpy is None:
        print("Este script roda dentro do Blender "
              "(blender --background --python templates/blender_materiais.py).")
        return
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parsed = _parse_args(argv)
    if parsed is None:
        return
    studio, use_textures, materials_dir = parsed
    create_all_materials(materials_dir, use_textures=use_textures)
    build_studio(studio)


if __name__ == "__main__":
    main()
