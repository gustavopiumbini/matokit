#!/usr/bin/env python3
"""Cena Blender de produto: placeholder, estúdio de luz, câmera orbital, render.

Rode DENTRO do Blender (não é Python comum):
    blender --background --python templates/blender_produto.py -- \
        --frames 150 --out render/ --res 1080x1920

Troque o placeholder pelo seu modelo: importe um .obj/.glb com --model,
ou edite a função criar_produto() para montar a peça com primitivas.
Sem modelo, gera uma garrafa/caixa estilizada para testar luz e câmera.
"""
import argparse
import math
import os
import sys

try:
    import bpy
    from mathutils import Vector
except ImportError:
    sys.exit("Este script roda dentro do Blender:\n"
             "  blender --background --python blender_produto.py -- --help")


def limpar_cena():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for bloco in (bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for item in list(bloco):
            bloco.remove(item)


def material(nome, cor, metalico=0.0, rugosidade=0.35):
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*cor, 1.0)
    bsdf.inputs["Metallic"].default_value = metalico
    bsdf.inputs["Roughness"].default_value = rugosidade
    return mat


def criar_produto(modelo=None):
    """Importa o modelo do usuário ou cria um placeholder elegante."""
    if modelo and os.path.exists(modelo):
        ext = os.path.splitext(modelo)[1].lower()
        if ext == ".obj":
            bpy.ops.wm.obj_import(filepath=modelo)
        elif ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=modelo)
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=modelo)
        else:
            raise ValueError(f"Formato não suportado: {ext} (use .obj, .glb ou .fbx)")
        objetos = [o for o in bpy.context.selected_objects if o.type == "MESH"]
        if not objetos:
            raise RuntimeError("Nenhuma malha encontrada no modelo importado.")
        # centraliza e normaliza a altura para ~1.6 unidades
        bpy.ops.object.select_all(action="DESELECT")
        for o in objetos:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objetos[0]
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        altura = max(o.dimensions.z for o in objetos) or 1.0
        escala = 1.6 / altura
        for o in objetos:
            o.scale = (escala, escala, escala)
            o.location.z = 0.8
        return objetos[0]

    # Placeholder: garrafa estilizada (corpo + ombro + tampa)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=1.25, location=(0, 0, 0.625))
    corpo = bpy.context.active_object
    corpo.name = "Produto"
    corpo.data.materials.append(material("ProdutoCorpo", (0.05, 0.05, 0.06),
                                         metalico=0.1, rugosidade=0.25))
    bpy.ops.object.shade_smooth()

    bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.16, depth=0.35,
                                    location=(0, 0, 1.425))
    ombro = bpy.context.active_object
    ombro.data.materials.append(corpo.data.materials[0])
    bpy.ops.object.shade_smooth()

    bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.22, location=(0, 0, 1.71))
    tampa = bpy.context.active_object
    tampa.data.materials.append(material("ProdutoTampa", (0.85, 0.68, 0.35),
                                         metalico=0.9, rugosidade=0.3))
    bpy.ops.object.shade_smooth()

    # faixa dourada (rótulo minimalista)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.425, depth=0.34, location=(0, 0, 0.62))
    faixa = bpy.context.active_object
    faixa.data.materials.append(material("ProdutoFaixa", (0.85, 0.68, 0.35),
                                         metalico=0.6, rugosidade=0.4))
    bpy.ops.object.shade_smooth()
    return corpo


def criar_estudio():
    """Chão infinito (curva ciclorama simplificada) + fundo escuro."""
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    chao = bpy.context.active_object
    chao.name = "Chao"
    chao.data.materials.append(material("ChaoMat", (0.03, 0.03, 0.035),
                                        rugosidade=0.55))
    mundo = bpy.data.worlds["World"] if "World" in bpy.data.worlds \
        else bpy.data.worlds.new("World")
    bpy.context.scene.world = mundo
    mundo.use_nodes = True
    fundo = mundo.node_tree.nodes["Background"]
    fundo.inputs[0].default_value = (0.012, 0.012, 0.015, 1.0)
    fundo.inputs[1].default_value = 1.0


def criar_luzes():
    """Estúdio de 3 pontos: chave quente, preenchimento frio, recorte."""
    def luz(nome, tipo, loc, energia, cor, tamanho=2.0):
        dados = bpy.data.lights.new(nome, tipo)
        dados.energy = energia
        dados.color = cor
        if tipo == "AREA":
            dados.shape = "RECTANGLE"
            dados.size = tamanho
            dados.size_y = tamanho * 1.6
        obj = bpy.data.objects.new(nome, dados)
        obj.location = loc
        bpy.context.collection.objects.link(obj)
        # aponta para o produto (0,0,0.85)
        direcao = Vector((0, 0, 0.85)) - Vector(loc)
        obj.rotation_euler = direcao.to_track_quat("-Z", "Y").to_euler()
        return obj

    luz("Chave", "AREA", (2.6, -2.4, 3.2), 900, (1.0, 0.88, 0.72), 2.2)
    luz("Preenchimento", "AREA", (-3.0, -1.6, 1.6), 260, (0.75, 0.85, 1.0), 2.6)
    luz("Recorte", "AREA", (0.4, 3.0, 3.6), 1100, (1.0, 0.95, 0.85), 1.6)


def criar_camera_orbital(frames, raio=4.2, altura=1.35, voltas=1.0):
    dados = bpy.data.cameras.new("Camera")
    dados.lens = 55
    cam = bpy.data.objects.new("Camera", dados)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    alvo = bpy.data.objects.new("Alvo", None)
    alvo.location = (0, 0, 0.85)
    bpy.context.collection.objects.link(alvo)
    trava = cam.constraints.new("TRACK_TO")
    trava.target = alvo
    trava.track_axis = "TRACK_NEGATIVE_Z"
    trava.up_axis = "UP_Y"

    cena = bpy.context.scene
    cena.frame_start = 1
    cena.frame_end = frames
    for f in range(1, frames + 1):
        t = (f - 1) / max(1, frames - 1)
        # ease suave nas pontas do giro
        e = t * t * (3 - 2 * t)
        ang = -math.pi / 2 + e * math.tau * voltas
        cam.location = (math.cos(ang) * raio, math.sin(ang) * raio,
                        altura + math.sin(e * math.pi) * 0.35)
        cam.keyframe_insert(data_path="location", frame=f)
    return cam


def configurar_render(args):
    cena = bpy.context.scene
    largura, altura = (int(x) for x in args.res.lower().split("x"))
    cena.render.resolution_x = largura
    cena.render.resolution_y = altura
    cena.render.resolution_percentage = 100
    cena.render.fps = args.fps
    cena.render.image_settings.file_format = "PNG"
    cena.render.filepath = os.path.join(args.out, "frame_")
    # EEVEE é rápido e suficiente para produto; Cycles se pedir --cycles
    cena.render.engine = "CYCLES" if args.cycles else "BLENDER_EEVEE_NEXT"
    if args.cycles:
        cena.cycles.samples = 64
        cena.cycles.use_denoising = True
    cena.view_settings.view_transform = "Filmic"
    cena.view_settings.look = "Medium High Contrast"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Render orbital de produto no Blender.")
    ap.add_argument("--model", default=None, help="modelo .obj/.glb/.fbx (opcional)")
    ap.add_argument("--frames", type=int, default=150, help="frames do giro (150 = 5s a 30fps)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--res", default="1080x1920", help="resolução LARGURAxALTURA")
    ap.add_argument("--out", default="render", help="pasta dos PNGs")
    ap.add_argument("--cycles", action="store_true", help="Cycles (lento, mais realista)")
    ap.add_argument("--no-render", action="store_true",
                    help="só monta a cena e salva cena.blend (para aprovar frames)")
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    limpar_cena()
    criar_estudio()
    criar_produto(args.model)
    criar_luzes()
    criar_camera_orbital(args.frames)
    configurar_render(args)

    blend = os.path.join(args.out, "cena.blend")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend))
    print(f"Cena salva em {blend}")

    if args.no_render:
        print("Modo aprovação: renderize 1 frame com "
              f"blender -b {blend} -f 1")
        return
    bpy.ops.render.render(animation=True)
    print(f"Frames em {args.out}/ — monte com:")
    print(f"  ffmpeg -framerate {args.fps} -i {args.out}/frame_%04d.png "
          "-c:v libx264 -crf 18 -pix_fmt yuv420p produto.mp4")


if __name__ == "__main__":
    main()
