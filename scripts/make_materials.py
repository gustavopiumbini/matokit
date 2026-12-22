#!/usr/bin/env python3
"""Gera materiais PBR procedurais, determinísticos e tileáveis.

Somente numpy + Pillow. Nenhum arquivo de terceiros é usado: todas as texturas
são sintetizadas por ruído periódico (frequências inteiras no domínio da
textura), padrões analíticos com períodos inteiros e hashes de células com
contagem inteira. Por isso a borda direita continua na esquerda e a inferior
na superior.

Saída padrão: ../assets/materiais/<slug>/{diffuse,roughness,bump}.png
e ../assets/materiais/materials.json.

Uso:
    python3 scripts/make_materials.py
    python3 scripts/make_materials.py --out assets/materiais --size 512
"""

from __future__ import annotations

import argparse
import json
import math
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image


# ---------------------------------------------------------------------------
# Utilidades de cor e ruído periódico
# ---------------------------------------------------------------------------

def hex_rgb(value: str) -> np.ndarray:
    value = value.lstrip("#")
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def mix(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Mistura duas cores RGB por um campo t (H,W) em [0,1]."""
    t = np.clip(t, 0.0, 1.0)[..., None]
    return a[None, None, :] * (1.0 - t) + b[None, None, :] * t


def normalize(field: np.ndarray, lo: float = 1.0, hi: float = 99.0) -> np.ndarray:
    a, b = np.percentile(field, [lo, hi])
    if b - a < 1e-12:
        return np.full_like(field, 0.5, dtype=np.float64)
    return np.clip((field - a) / (b - a), 0.0, 1.0)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class PeriodicNoise:
    """Ruído espectral periódico.

    As frequências são inteiras, logo o campo é exatamente periódico no
    quadrado unitário. `power` controla a queda espectral: valores maiores
    geram campos mais suaves; valores menores, mais grão.
    """

    def __init__(self, size: int):
        self.size = size
        fy = np.fft.fftfreq(size) * size
        fx = np.fft.rfftfreq(size) * size
        self.fx, self.fy = np.meshgrid(fx, fy)
        self.radius = np.sqrt(self.fx ** 2 + self.fy ** 2)

    def field(self, seed: int, power: float = 1.7, max_freq: float = 96.0,
              anisotropy: float = 1.0, angle: float = 0.0) -> np.ndarray:
        """Campo em [0,1]. anisotropy>1 estica as feições ao longo de x."""
        rng = np.random.default_rng(seed)
        if anisotropy != 1.0 or angle != 0.0:
            ca, sa = math.cos(angle), math.sin(angle)
            rx = ca * self.fx + sa * self.fy
            ry = -sa * self.fx + ca * self.fy
            radius = np.sqrt((rx / anisotropy) ** 2 + ry ** 2)
        else:
            radius = self.radius
        amp = 1.0 / np.power(1.0 + radius, power)
        amp[radius > max_freq] = 0.0
        amp[0, 0] = 0.0
        spectrum = amp * (rng.standard_normal(amp.shape) + 1j * rng.standard_normal(amp.shape))
        field = np.fft.irfft2(spectrum, s=(self.size, self.size))
        return normalize(field)

    def fbm(self, seed: int, octaves: int = 4, power: float = 1.55) -> np.ndarray:
        """Soma de campos periódicos com frequências crescentes."""
        total = np.zeros((self.size, self.size), dtype=np.float64)
        weight = 0.0
        for i in range(octaves):
            w = 0.55 ** i
            total += w * self.field(seed + 101 * i, power=power,
                                    max_freq=min(16.0 * (2 ** i), self.size / 2))
            weight += w
        return normalize(total / weight)


def cell_hash(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    """Hash determinístico de células inteiras, em [0,1]."""
    x = (ix.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
         ^ iy.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)
         ^ np.uint64((seed * 0x165667B19E3779F9) & 0xFFFFFFFFFFFFFFFF))
    x ^= x >> np.uint64(29)
    x *= np.uint64(0xBF58476D1CE4E5B9)
    x ^= x >> np.uint64(32)
    return (x & np.uint64(0xFFFFFF)).astype(np.float64) / float(0xFFFFFF)


# ---------------------------------------------------------------------------
# Especificações dos materiais
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Material:
    slug: str
    nome: str
    categoria: str
    pattern: str
    base: str
    secondary: str
    accent: str
    metallic: float
    roughness: float
    uso: str
    texture_scale: float = 1.0
    transmission: float = 0.0
    alpha: float = 1.0


M = Material
MATERIAIS: list[Material] = [
    # Madeira
    M("madeira-clara", "Madeira clara", "madeira", "wood", "#b98a5a", "#e2c298", "#8a5f38", 0.0, 0.62, "móveis, fundos, caixas e cenografia quente", 1.4),
    M("madeira-escura", "Madeira escura", "madeira", "wood", "#4a2d1d", "#7a4b2c", "#2b170e", 0.0, 0.58, "móveis premium, painéis e produto artesanal", 1.4),
    M("madeira-nogueira", "Madeira nogueira", "madeira", "wood", "#5d3a28", "#96684a", "#38200f", 0.0, 0.55, "móveis, embalagens e superfícies editoriais", 1.5),
    M("bambu", "Bambu", "madeira", "bamboo", "#c8a86a", "#e8d39a", "#9a7a3e", 0.0, 0.5, "produtos naturais, tapetes e divisórias", 2.0),
    # Pedra / mineral
    M("marmore-branco", "Mármore branco", "pedra", "marble", "#e8e6e1", "#f7f5f0", "#8d9299", 0.0, 0.28, "bancadas, cosméticos e fundos de luxo", 1.1),
    M("marmore-preto", "Mármore preto", "pedra", "marble", "#17181a", "#2c2e33", "#c9b98a", 0.0, 0.24, "perfumes, joias e fundos dramáticos", 1.1),
    M("marmore-verde", "Mármore verde", "pedra", "marble", "#1e4038", "#35685a", "#d8e2d5", 0.0, 0.3, "produtos premium e cenografia editorial", 1.1),
    M("marmore-rosa", "Mármore rosa", "pedra", "marble", "#d9b3ac", "#f0d8d2", "#9c6a63", 0.0, 0.32, "beleza, papelaria e fundos suaves", 1.1),
    M("granito-cinza", "Granito cinza", "pedra", "granite", "#777c82", "#a8adb2", "#3c4046", 0.0, 0.42, "bancadas, pisos e bases de produto", 2.2),
    M("ardosia", "Ardósia", "pedra", "slate", "#34383d", "#565d64", "#1d2024", 0.0, 0.68, "fundos gastronômicos, telhados e painéis", 1.6),
    M("pedra-natural", "Pedra natural", "pedra", "stone", "#8a7f70", "#b3a693", "#5d5347", 0.0, 0.82, "muros, bases rústicas e paisagismo", 1.5),
    M("concreto-claro", "Concreto claro", "construcao", "concrete", "#a9a9a4", "#c6c6c0", "#7e7e78", 0.0, 0.86, "fundos urbanos, arquitetura e streetwear", 1.3),
    M("concreto-escuro", "Concreto escuro", "construcao", "concrete", "#55565a", "#74757a", "#333438", 0.0, 0.88, "fundos industriais e produtos técnicos", 1.3),
    M("tijolo-vermelho", "Tijolo vermelho", "construcao", "brick", "#8f4632", "#b4654a", "#cbb9a4", 0.0, 0.9, "paredes, cenários urbanos e fachadas", 1.0),
    M("tijolo-branco", "Tijolo branco", "construcao", "brick", "#d8d2c8", "#efe9df", "#a99f8f", 0.0, 0.84, "interiores claros e fundos de lifestyle", 1.0),
    M("azulejo-azul", "Azulejo azul", "ceramica", "tile", "#2f5f8f", "#5b8fbc", "#e8eef2", 0.0, 0.22, "cozinhas, banheiros e fundos gráficos", 1.0),
    M("terrazzo-claro", "Terrazzo claro", "pedra", "terrazzo", "#ddd6ca", "#f2ede3", "#9c5b45", 0.0, 0.38, "bancadas, mesas e fundos de design", 1.8),
    M("terrazzo-escuro", "Terrazzo escuro", "pedra", "terrazzo", "#33343a", "#4a4c54", "#c8a165", 0.0, 0.36, "bares, cosméticos e superfícies premium", 1.8),
    # Couro / tecido
    M("couro-marrom", "Couro marrom", "couro", "leather", "#6e4126", "#96603a", "#472812", 0.0, 0.58, "bolsas, calçados, capas e acessórios", 2.4),
    M("couro-preto", "Couro preto", "couro", "leather", "#1c1c1e", "#343437", "#0c0c0d", 0.0, 0.52, "jaquetas, bolsas e produtos premium", 2.4),
    M("camurca-bege", "Camurça bege", "couro", "suede", "#b08a68", "#cbaa86", "#8a684a", 0.0, 0.94, "calçados, bolsas e estofados", 2.2),
    M("denim-azul", "Denim azul", "tecido", "denim", "#2e4a73", "#4c6d99", "#d8dde2", 0.0, 0.92, "jeans, jaquetas e moda streetwear", 3.0),
    M("linho-natural", "Linho natural", "tecido", "linen", "#cbb99c", "#e2d5bc", "#a38d6c", 0.0, 0.95, "roupas, cortinas e fundos orgânicos", 3.0),
    M("tecido-algodao", "Tecido de algodão", "tecido", "fabric", "#d9d4cc", "#efeae2", "#b5aa9c", 0.0, 0.96, "camisetas, panos e produtos têxteis", 3.2),
    M("veludo-verde", "Veludo verde", "tecido", "velvet", "#173f33", "#2c6652", "#0c261e", 0.0, 0.98, "estofados, moda e fundos luxuosos", 2.0),
    M("cetim-rosa", "Cetim rosa", "tecido", "satin", "#c98b9b", "#eec3cd", "#a56678", 0.0, 0.42, "lingerie, vestidos e beleza", 1.8),
    M("tweed-cinza", "Tweed cinza", "tecido", "tweed", "#6d6a66", "#98938c", "#45423f", 0.0, 0.97, "casacos, bolsas e estofados clássicos", 3.0),
    M("feltro-cinza", "Feltro cinza", "tecido", "felt", "#7b7d80", "#9a9c9f", "#5b5d60", 0.0, 0.99, "artesanato, acústica e fundos neutros", 2.6),
    M("palha-natural", "Palha natural", "tecido", "straw", "#c2a166", "#e0c48d", "#96753e", 0.0, 0.9, "chapéus, bolsas e produtos artesanais", 2.4),
    # Metal
    M("aco-escovado", "Aço escovado", "metal", "brushed", "#9aa0a6", "#c9ced3", "#6e747b", 1.0, 0.34, "eletrodomésticos, relógios e hardware", 2.0),
    M("ouro-escovado", "Ouro escovado", "metal", "brushed", "#b98a3e", "#e5c476", "#8a6425", 1.0, 0.3, "joias, embalagens premium e troféus", 2.0),
    M("cobre-escovado", "Cobre escovado", "metal", "brushed", "#9c5a3c", "#cf8a5f", "#6f3d26", 1.0, 0.36, "utensílios, luminárias e detalhes", 2.0),
    M("latao-polido", "Latão polido", "metal", "brushed", "#a8843c", "#dec07a", "#7a5c24", 1.0, 0.22, "ferragens, instrumentos e decoração", 1.8),
    M("titanio-fosco", "Titânio fosco", "metal", "brushed", "#7d8288", "#a6abb1", "#565b61", 1.0, 0.46, "relógios, bikes e produtos técnicos", 2.0),
    M("aluminio-anodizado", "Alumínio anodizado", "metal", "anodized", "#3d5a78", "#6283a3", "#263c52", 0.9, 0.4, "eletrônicos, garrafas e acessórios", 1.8),
    M("zinco-galvanizado", "Zinco galvanizado", "metal", "galvanized", "#8d959b", "#bcc2c7", "#646c72", 0.9, 0.55, "telhas, baldes e cenografia industrial", 1.6),
    M("ferrugem", "Ferrugem", "metal", "rust", "#6e3d24", "#a35c2e", "#3c2417", 0.25, 0.95, "sucata, cenários pós-apocalípticos e textura grunge", 1.8),
    M("aco-corten", "Aço corten", "metal", "rust", "#7a4a2f", "#a86a42", "#4e2e1c", 0.45, 0.82, "fachadas, esculturas e paisagismo", 1.5),
    M("fibra-carbono", "Fibra de carbono", "composto", "carbon", "#17181a", "#33363b", "#050607", 0.35, 0.38, "automotivo, bikes, cases e esporte", 3.0),
    # Sintéticos / outros
    M("plastico-fosco", "Plástico fosco", "plastico", "plastic", "#d8d8d8", "#f0f0f0", "#b8b8b8", 0.0, 0.72, "embalagens, brinquedos e eletrônicos", 2.0),
    M("plastico-brilhante", "Plástico brilhante", "plastico", "plastic", "#22252a", "#3a3e45", "#111317", 0.0, 0.18, "eletrônicos, cosméticos e eletrodomésticos", 2.0),
    M("acrilico-vermelho", "Acrílico vermelho", "plastico", "acrylic", "#a51f2d", "#d64552", "#6f1220", 0.0, 0.12, "displays, placas e produtos coloridos", 1.4, transmission=0.25),
    M("borracha-preta", "Borracha preta", "borracha", "rubber", "#1e1f21", "#323438", "#101112", 0.0, 0.92, "pneus, solas, grips e vedações", 2.6),
    M("espuma-cinza", "Espuma cinza", "borracha", "foam", "#8b8e91", "#aeb1b4", "#66696c", 0.0, 0.99, "embalagens, colchões e isolamento", 2.8),
    M("vinil-preto", "Vinil preto", "plastico", "vinyl", "#202124", "#37393e", "#121316", 0.0, 0.45, "discos, capas, bancos e revestimentos", 2.8),
    M("papel-kraft", "Papel kraft", "papel", "paper", "#b08a5e", "#caa87c", "#8a6844", 0.0, 0.94, "embalagens, caixas e papelaria artesanal", 2.2),
    M("papel-branco", "Papel branco", "papel", "paper", "#eceae4", "#f8f6f0", "#d2cec2", 0.0, 0.9, "livros, cartões e fundos limpos", 2.2),
    M("cortica", "Cortiça", "natural", "cork", "#b58a5c", "#d3ac7c", "#7d5a36", 0.0, 0.92, "rolhas, quadros, bases e decoração", 2.4),
    M("ceramica-branca", "Cerâmica branca", "ceramica", "ceramic", "#e9e7e2", "#f7f5f0", "#c9c4b8", 0.0, 0.2, "louças, vasos e sanitários", 1.6),
    M("ceramica-terracota", "Cerâmica terracota", "ceramica", "ceramic", "#a65c40", "#c47e5c", "#7d4129", 0.0, 0.62, "vasos, telhas e artesanato", 1.8),
    M("vidro-fosco", "Vidro fosco", "vidro", "frosted", "#cfd8d6", "#eef3f1", "#9fb0ac", 0.0, 0.42, "divisórias, luminárias e embalagens", 1.6, transmission=0.85),
    M("areia", "Areia", "natural", "sand", "#c9ab7c", "#e4cc9e", "#a18155", 0.0, 0.98, "praias, dunas e fundos naturais", 2.6),
    M("grama-sintetica", "Grama sintética", "natural", "grass", "#2e6b34", "#4c9448", "#1c4722", 0.0, 0.96, "campos, jardins e cenários esportivos", 3.0),
    M("neve-gelo", "Neve e gelo", "natural", "snow", "#dfe9ee", "#f7fbfd", "#aec6d2", 0.0, 0.55, "inverno, bebidas geladas e paisagens", 1.8),
]


# ---------------------------------------------------------------------------
# Padrões. Cada um devolve (t, altura, variação_de_roughness, máscara_accent,
# rgb_opcional). Todos os períodos são inteiros -> tileável.
# ---------------------------------------------------------------------------

class PatternFactory:
    def __init__(self, size: int):
        self.size = size
        self.noise = PeriodicNoise(size)
        axis = np.arange(size, dtype=np.float64) / size
        self.u, self.v = np.meshgrid(axis, axis)
        self.x = self.u * 2.0 * math.pi
        self.y = self.v * 2.0 * math.pi

    def _seed(self, spec: Material, salt: int) -> int:
        return zlib.crc32(spec.slug.encode("utf-8")) + salt * 7919

    def build(self, spec: Material):
        fn = getattr(self, "p_" + spec.pattern)
        return fn(spec)

    # -- base genérica ------------------------------------------------------
    def _fbm(self, spec, salt=1, octaves=4, power=1.55):
        return self.noise.fbm(self._seed(spec, salt), octaves=octaves, power=power)

    def _grain(self, spec, salt=9, power=0.55, max_freq=180.0):
        return self.noise.field(self._seed(spec, salt), power=power, max_freq=max_freq)

    # -- madeira ------------------------------------------------------------
    def p_wood(self, spec):
        warp = self._fbm(spec, 1, 3, 1.8)
        rings = 0.5 + 0.5 * np.sin(2 * math.pi * (self.v * 11 + warp * 0.55)
                                   + 0.7 * np.sin(self.x * 2 + warp * 3.0))
        grain = self.noise.field(self._seed(spec, 2), power=1.1, max_freq=140,
                                 anisotropy=14.0)
        t = normalize(0.72 * rings + 0.38 * grain)
        height = 0.65 * rings + 0.35 * grain
        return t, height, grain, smoothstep(0.82, 0.97, 1.0 - rings) * 0.55, None

    def p_bamboo(self, spec):
        nodes = np.abs(np.sin(math.pi * self.u * 4)) ** 0.35
        # estrias verticais
        streak = self.noise.field(self._seed(spec, 3), power=1.0, max_freq=140,
                                  anisotropy=0.08)
        t = normalize(0.55 * nodes + 0.45 * streak)
        height = nodes * 0.8 + streak * 0.2
        joint = smoothstep(0.94, 1.0, 1.0 - nodes)
        return t, height, streak, joint * 0.7, None

    # -- pedra --------------------------------------------------------------
    def p_marble(self, spec):
        warp = self._fbm(spec, 1, 4, 1.9)
        vein_phase = self.u * 3 + self.v * 1 + warp * 3.2
        vein = np.abs(np.sin(math.pi * vein_phase))
        vein = 1.0 - np.power(vein, 0.07)          # veios finos e escuros
        soft = self._fbm(spec, 2, 3, 2.1)
        t = normalize(0.35 + 0.65 * soft)
        accent = smoothstep(0.42, 0.9, vein)
        height = 0.5 + 0.18 * (soft - 0.5) - 0.12 * vein
        return t, height, soft, accent, None

    def p_granite(self, spec):
        base = self._fbm(spec, 1, 3, 1.5)
        speck_a = smoothstep(0.72, 0.8, self._grain(spec, 2, 0.7, 150))
        speck_b = smoothstep(0.74, 0.82, self._grain(spec, 3, 0.7, 150))
        t = normalize(0.45 * base + 0.55 * speck_a)
        height = 0.5 + 0.3 * (self._grain(spec, 4, 0.8, 160) - 0.5)
        return t, height, base, speck_b * 0.85, None

    def p_slate(self, spec):
        layers = 0.5 + 0.5 * np.sin(2 * math.pi * (self.v * 14 + self._fbm(spec, 1, 3, 2.0) * 0.7))
        rough = self._fbm(spec, 2, 4, 1.35)
        t = normalize(0.55 * rough + 0.45 * layers)
        height = 0.45 * layers + 0.55 * rough
        return t, height, rough, smoothstep(0.85, 0.98, layers) * 0.4, None

    def p_stone(self, spec):
        base = self._fbm(spec, 1, 5, 1.35)
        crack = 1.0 - np.power(np.abs(np.sin(math.pi * (self.u * 2 + base * 2.6))), 0.12)
        t = normalize(base)
        height = base * 0.85 + self._grain(spec, 2, 0.9, 120) * 0.15
        return t, height, base, smoothstep(0.6, 0.95, crack) * 0.6, None

    def p_concrete(self, spec):
        base = self._fbm(spec, 1, 4, 1.7)
        pores = smoothstep(0.8, 0.88, self._grain(spec, 2, 0.65, 170))
        stain = self.noise.field(self._seed(spec, 3), power=2.4, max_freq=24)
        t = normalize(0.62 * base + 0.38 * stain)
        height = 0.55 + 0.35 * (base - 0.5) - 0.45 * pores
        return t, height, base, pores * 0.65, None

    def p_terrazzo(self, spec):
        base_col = hex_rgb(spec.base)
        light_col = hex_rgb(spec.secondary)
        rgb = mix(base_col, light_col, self._fbm(spec, 1, 3, 2.0) * 0.55)
        chip_colors = ["#9c5b45", "#5d6b73", "#c8a165", "#7a7f6a", "#e6ded0", "#4a4c54"]
        height = np.full_like(self.u, 0.52)
        for i, color in enumerate(chip_colors):
            field = self.noise.field(self._seed(spec, 10 + i), power=1.15,
                                     max_freq=42 + 7 * i)
            mask = smoothstep(0.78, 0.815, field)
            rgb = rgb * (1 - mask[..., None]) + hex_rgb(color)[None, None, :] * mask[..., None]
            height = height + mask * 0.05
        rough = self._fbm(spec, 2, 3, 1.8)
        return np.zeros_like(self.u), height, rough, np.zeros_like(self.u), rgb

    # -- construção / cerâmica ---------------------------------------------
    def _grid(self, nx: int, ny: int, offset_rows: bool = False):
        row = np.floor(self.v * ny)
        shift = (row % 2) * 0.5 if offset_rows else 0.0
        col = np.floor(self.u * nx + shift)
        fu = np.mod(self.u * nx + shift, 1.0)
        fv = np.mod(self.v * ny, 1.0)
        return col, row, fu, fv

    def p_brick(self, spec):
        col, row, fu, fv = self._grid(4, 8, offset_rows=True)
        mortar = smoothstep(0.055, 0.035, np.minimum(np.minimum(fu, 1 - fu),
                                                     np.minimum(fv, 1 - fv) * 0.55))
        per_brick = cell_hash(col, row, self._seed(spec, 1))
        grain = self._grain(spec, 2, 0.85, 150)
        t = normalize(0.25 + 0.55 * per_brick + 0.35 * grain)
        height = (1.0 - mortar) * (0.72 + 0.2 * per_brick) + mortar * 0.28
        return t, height, grain, mortar, None

    def p_tile(self, spec):
        col, row, fu, fv = self._grid(4, 4)
        grout = smoothstep(0.035, 0.02, np.minimum(np.minimum(fu, 1 - fu),
                                                   np.minimum(fv, 1 - fv)))
        per_tile = cell_hash(col, row, self._seed(spec, 1))
        motif = 0.5 + 0.5 * np.sin(2 * math.pi * (fu * 2)) * np.sin(2 * math.pi * (fv * 2))
        t = normalize(0.35 + 0.4 * per_tile + 0.35 * motif)
        height = (1.0 - grout) * 0.78 + grout * 0.3
        return t, height, motif, grout, None

    def p_ceramic(self, spec):
        base = self.noise.field(self._seed(spec, 1), power=2.3, max_freq=36)
        crackle = 1.0 - np.power(np.abs(np.sin(math.pi * (self.u * 5 + self.v * 3
                                                          + self._fbm(spec, 2, 3, 2.0) * 2.0))), 0.1)
        t = normalize(0.3 + 0.7 * base)
        height = 0.55 + 0.16 * (base - 0.5) - 0.1 * crackle
        return t, height, base, smoothstep(0.72, 0.97, crackle) * 0.45, None

    # -- couro / tecido -----------------------------------------------------
    def p_leather(self, spec):
        cells = self._fbm(spec, 1, 4, 1.25)
        crease = 1.0 - np.power(np.abs(np.sin(math.pi * (cells * 3.0))), 0.35)
        grain = self._grain(spec, 2, 0.8, 160)
        t = normalize(0.6 * cells + 0.4 * grain)
        height = 0.62 * cells + 0.38 * grain - 0.18 * crease
        return t, height, grain, smoothstep(0.75, 0.97, crease) * 0.5, None

    def p_suede(self, spec):
        nap = self.noise.field(self._seed(spec, 1), power=1.15, max_freq=90,
                               anisotropy=5.0, angle=0.5)
        grain = self._grain(spec, 2, 0.6, 180)
        t = normalize(0.65 * nap + 0.35 * grain)
        return t, 0.5 + 0.25 * (grain - 0.5), grain, np.zeros_like(self.u), None

    def _weave(self, spec, freq=64, irregular=0.25):
        warp = self._fbm(spec, 1, 3, 2.0)
        warp_x = 0.5 + 0.5 * np.sin(2 * math.pi * self.u * freq + (warp - 0.5) * irregular * 8)
        warp_y = 0.5 + 0.5 * np.sin(2 * math.pi * self.v * freq + (warp - 0.5) * irregular * 8)
        weave = np.maximum(warp_x, warp_y)
        checker = ((np.floor(self.u * freq) + np.floor(self.v * freq)) % 2)
        return weave, checker, warp

    def p_fabric(self, spec):
        weave, checker, warp = self._weave(spec, 56)
        t = normalize(0.55 * weave + 0.25 * checker + 0.35 * warp)
        return t, weave, warp, np.zeros_like(self.u), None

    def p_linen(self, spec):
        weave, checker, warp = self._weave(spec, 44, irregular=0.8)
        slub = self.noise.field(self._seed(spec, 2), power=1.0, max_freq=110,
                                anisotropy=9.0)
        t = normalize(0.5 * weave + 0.3 * warp + 0.35 * slub)
        return t, 0.7 * weave + 0.3 * slub, slub, smoothstep(0.86, 0.97, slub) * 0.35, None

    def p_denim(self, spec):
        twill = 0.5 + 0.5 * np.sin(2 * math.pi * ((self.u + self.v) * 64))
        weft = 0.5 + 0.5 * np.sin(2 * math.pi * self.v * 64)
        fade = self._fbm(spec, 1, 3, 2.0)
        t = normalize(0.62 * twill + 0.18 * weft + 0.4 * fade)
        accent = smoothstep(0.88, 0.99, weft) * 0.55
        return t, 0.65 * twill + 0.35 * weft, fade, accent, None

    def p_velvet(self, spec):
        nap = self.noise.field(self._seed(spec, 1), power=1.9, max_freq=48,
                               anisotropy=6.0, angle=1.1)
        sheen = 0.5 + 0.5 * np.sin(2 * math.pi * (self.u * 2 + nap * 1.5))
        t = normalize(0.7 * nap + 0.45 * sheen)
        return t, 0.5 + 0.12 * (nap - 0.5), nap, np.zeros_like(self.u), None

    def p_satin(self, spec):
        fold = 0.5 + 0.5 * np.sin(2 * math.pi * (self.u * 3 + self._fbm(spec, 1, 3, 2.2) * 1.2))
        weave, _, _ = self._weave(spec, 72, irregular=0.1)
        t = normalize(0.78 * fold + 0.22 * weave)
        return t, 0.45 + 0.35 * fold, fold, np.zeros_like(self.u), None

    def p_tweed(self, spec):
        weave, checker, warp = self._weave(spec, 40, irregular=0.6)
        fleck = smoothstep(0.8, 0.88, self._grain(spec, 2, 0.75, 150))
        t = normalize(0.45 * weave + 0.35 * checker + 0.35 * warp)
        return t, weave, warp, fleck * 0.8, None

    def p_felt(self, spec):
        fiber = self.noise.field(self._seed(spec, 1), power=0.75, max_freq=170,
                                 anisotropy=4.0, angle=0.7)
        base = self._fbm(spec, 2, 3, 1.9)
        t = normalize(0.55 * fiber + 0.5 * base)
        return t, 0.5 + 0.3 * (fiber - 0.5), fiber, np.zeros_like(self.u), None

    def p_straw(self, spec):
        col, row, fu, fv = self._grid(10, 10)
        over = ((col + row) % 2)
        strand = np.where(over > 0.5,
                          0.5 + 0.5 * np.sin(2 * math.pi * fv * 3),
                          0.5 + 0.5 * np.sin(2 * math.pi * fu * 3))
        tint = cell_hash(col, row, self._seed(spec, 1))
        t = normalize(0.55 * strand + 0.45 * tint)
        return t, strand, tint, smoothstep(0.92, 1.0, 1.0 - strand) * 0.4, None

    # -- metal --------------------------------------------------------------
    def p_brushed(self, spec):
        # Linhas horizontais: varia rápido em v, devagar em u.
        streak = self.noise.field(self._seed(spec, 1), power=0.95, max_freq=190,
                                  anisotropy=0.045)
        sheen = self.noise.field(self._seed(spec, 2), power=2.2, max_freq=28)
        t = normalize(0.68 * streak + 0.42 * sheen)
        return t, 0.5 + 0.28 * (streak - 0.5), streak, np.zeros_like(self.u), None

    def p_anodized(self, spec):
        streak = self.noise.field(self._seed(spec, 1), power=1.15, max_freq=150,
                                  anisotropy=0.08)
        cloud = self._fbm(spec, 2, 3, 2.0)
        t = normalize(0.55 * streak + 0.5 * cloud)
        return t, 0.5 + 0.16 * (streak - 0.5), cloud, np.zeros_like(self.u), None

    def p_galvanized(self, spec):
        spangle = self._fbm(spec, 1, 3, 1.15)
        facets = np.floor(spangle * 7) / 7.0
        grain = self._grain(spec, 2, 0.9, 140)
        t = normalize(0.72 * facets + 0.35 * grain)
        return t, 0.5 + 0.2 * (facets - 0.5), grain, np.zeros_like(self.u), None

    def p_rust(self, spec):
        patch = self._fbm(spec, 1, 5, 1.3)
        pits = smoothstep(0.74, 0.86, self._grain(spec, 2, 0.7, 165))
        t = normalize(0.75 * patch + 0.4 * pits)
        height = 0.62 * patch + 0.38 * self._grain(spec, 3, 0.8, 160) - 0.3 * pits
        return t, height, patch, smoothstep(0.68, 0.9, patch) * 0.7, None

    def p_carbon(self, spec):
        col, row, fu, fv = self._grid(12, 12)
        horizontal = ((col + row) % 2) > 0.5
        shade_h = np.sin(math.pi * fv) * (0.65 + 0.35 * np.sin(2 * math.pi * fu * 4))
        shade_v = np.sin(math.pi * fu) * (0.65 + 0.35 * np.sin(2 * math.pi * fv * 4))
        weave = np.where(horizontal, shade_h, shade_v)
        t = normalize(weave)
        return t, weave, weave, smoothstep(0.9, 1.0, 1.0 - weave) * 0.5, None

    # -- sintéticos / naturais ---------------------------------------------
    def p_plastic(self, spec):
        cloud = self.noise.field(self._seed(spec, 1), power=2.5, max_freq=30)
        micro = self._grain(spec, 2, 0.9, 170)
        t = normalize(0.45 + 0.4 * cloud + 0.18 * micro)
        return t, 0.52 + 0.1 * (micro - 0.5), micro, np.zeros_like(self.u), None

    def p_acrylic(self, spec):
        cloud = self.noise.field(self._seed(spec, 1), power=2.6, max_freq=24)
        t = normalize(0.4 + 0.6 * cloud)
        return t, np.full_like(self.u, 0.5), cloud, np.zeros_like(self.u), None

    def p_rubber(self, spec):
        grain = self._grain(spec, 1, 0.7, 180)
        base = self._fbm(spec, 2, 3, 1.8)
        t = normalize(0.55 * grain + 0.5 * base)
        return t, 0.5 + 0.34 * (grain - 0.5), grain, np.zeros_like(self.u), None

    def p_foam(self, spec):
        cells = self._fbm(spec, 1, 4, 1.05)
        pores = smoothstep(0.7, 0.84, self._grain(spec, 2, 0.8, 130))
        t = normalize(0.65 * cells + 0.35 * pores)
        height = 0.66 * cells - 0.4 * pores + 0.2
        return t, height, cells, pores * 0.5, None

    def p_vinyl(self, spec):
        groove = 0.5 + 0.5 * np.sin(2 * math.pi * self.v * 96)
        cloud = self.noise.field(self._seed(spec, 1), power=2.3, max_freq=30)
        t = normalize(0.55 * groove + 0.5 * cloud)
        return t, 0.5 + 0.22 * (groove - 0.5), cloud, np.zeros_like(self.u), None

    def p_paper(self, spec):
        fiber = self.noise.field(self._seed(spec, 1), power=0.95, max_freq=160,
                                 anisotropy=7.0, angle=0.25)
        cloud = self._fbm(spec, 2, 3, 2.0)
        t = normalize(0.5 * fiber + 0.55 * cloud)
        return t, 0.5 + 0.22 * (fiber - 0.5), fiber, smoothstep(0.9, 0.98, fiber) * 0.3, None

    def p_cork(self, spec):
        cells = self._fbm(spec, 1, 4, 1.1)
        dark = smoothstep(0.66, 0.8, self._grain(spec, 2, 0.85, 105))
        light = smoothstep(0.72, 0.86, self._grain(spec, 3, 0.85, 105))
        t = normalize(0.6 * cells + 0.45 * light)
        height = 0.58 * cells + 0.3 * light - 0.25 * dark
        return t, height, cells, dark * 0.85, None

    def p_frosted(self, spec):
        cloud = self.noise.field(self._seed(spec, 1), power=1.65, max_freq=80)
        micro = self._grain(spec, 2, 0.85, 170)
        t = normalize(0.7 * cloud + 0.3 * micro)
        return t, 0.5 + 0.3 * (micro - 0.5), micro, np.zeros_like(self.u), None

    def p_sand(self, spec):
        ripple = 0.5 + 0.5 * np.sin(2 * math.pi * (self.v * 7 + self._fbm(spec, 1, 3, 2.0) * 0.9))
        grain = self._grain(spec, 2, 0.55, 190)
        sparkle = smoothstep(0.9, 0.97, self._grain(spec, 3, 0.5, 190))
        t = normalize(0.42 * ripple + 0.58 * grain)
        height = 0.55 * ripple + 0.45 * grain
        return t, height, grain, sparkle * 0.5, None

    def p_grass(self, spec):
        blades = self.noise.field(self._seed(spec, 1), power=0.8, max_freq=190,
                                  anisotropy=0.06)
        patch = self._fbm(spec, 2, 3, 1.8)
        t = normalize(0.68 * blades + 0.42 * patch)
        height = 0.35 + 0.65 * blades
        return t, height, blades, smoothstep(0.86, 0.98, blades) * 0.35, None

    def p_snow(self, spec):
        drift = self.noise.field(self._seed(spec, 1), power=2.2, max_freq=34)
        sparkle = smoothstep(0.88, 0.97, self._grain(spec, 2, 0.55, 185))
        t = normalize(0.35 + 0.65 * drift)
        height = 0.42 + 0.42 * drift + 0.16 * sparkle
        return t, height, drift, sparkle * 0.65, None


# ---------------------------------------------------------------------------
# Geração
# ---------------------------------------------------------------------------

def save_png(array: np.ndarray, path: Path) -> None:
    """array float em [0,1], (H,W) ou (H,W,3)."""
    data = np.clip(array, 0.0, 1.0)
    data = np.round(data * 255.0).astype(np.uint8)
    image = Image.fromarray(data)
    image.save(path, format="PNG", optimize=True, compress_level=6)


def generate(out_dir: Path, size: int, only: set[str] | None = None) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    factory = PatternFactory(size)
    entries: list[dict] = []

    for spec in MATERIAIS:
        if only and spec.slug not in only:
            continue
        t, height, rough_field, accent_mask, rgb_override = factory.build(spec)
        if rgb_override is not None:
            diffuse = rgb_override
        else:
            diffuse = mix(hex_rgb(spec.base), hex_rgb(spec.secondary), t)
            if np.any(accent_mask > 0):
                mask = np.clip(accent_mask, 0.0, 1.0)[..., None]
                diffuse = diffuse * (1.0 - mask) + hex_rgb(spec.accent)[None, None, :] * mask

        # Roughness: valor base do material modulado pelo padrão.
        roughness = np.clip(spec.roughness + (normalize(rough_field) - 0.5) * 0.22, 0.03, 1.0)
        bump = normalize(height, 0.5, 99.5)

        folder = out_dir / spec.slug
        folder.mkdir(parents=True, exist_ok=True)
        save_png(diffuse, folder / "diffuse.png")
        save_png(roughness, folder / "roughness.png")
        save_png(bump, folder / "bump.png")

        entries.append({
            "slug": spec.slug,
            "nome": spec.nome,
            "categoria": spec.categoria,
            "cor_base": spec.base,
            "cor_secundaria": spec.secondary,
            "cor_acento": spec.accent,
            "metallic": spec.metallic,
            "roughness": spec.roughness,
            "transmission": spec.transmission,
            "alpha": spec.alpha,
            "texture_scale": spec.texture_scale,
            "uso_sugerido": spec.uso,
            "texturas": {
                "diffuse": f"{spec.slug}/diffuse.png",
                "roughness": f"{spec.slug}/roughness.png",
                "bump": f"{spec.slug}/bump.png",
            },
        })
        print(f"  {spec.slug}")

    if only:
        # Regeneração seletiva: preserva o manifesto completo existente.
        print(f"OK (seletivo): {len(entries)} materiais regenerados")
        return entries
    manifest = {
        "nome": "Materiais PBR procedurais do pack",
        "licenca": "MIT + Commons Clause (gerados proceduralmente para este pack)",
        "tamanho_texturas_px": size,
        "tileavel": True,
        "gerador": "scripts/make_materials.py",
        "total": len(entries),
        "materiais": entries,
    }
    (out_dir / "materials.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    default_out = Path(__file__).resolve().parent.parent / "assets" / "materiais"
    parser.add_argument("--out", type=Path, default=default_out,
                        help="pasta de saída (padrão: assets/materiais do pack)")
    parser.add_argument("--size", type=int, default=512,
                        help="lado das texturas em px (padrão: 512)")
    parser.add_argument("--only", default="",
                        help="slugs separados por vírgula para regenerar só alguns")
    args = parser.parse_args()
    if args.size < 64 or args.size % 2:
        parser.error("--size deve ser par e >= 64")
    only = {s.strip() for s in args.only.split(",") if s.strip()} or None
    if only:
        unknown = only - {m.slug for m in MATERIAIS}
        if unknown:
            parser.error(f"slugs desconhecidos: {sorted(unknown)}")
    print(f"Gerando {len(only) if only else len(MATERIAIS)} materiais {args.size}x{args.size} em {args.out}")
    entries = generate(args.out, args.size, only)
    if not only:
        print(f"OK: {len(entries)} materiais + materials.json")


if __name__ == "__main__":
    main()
