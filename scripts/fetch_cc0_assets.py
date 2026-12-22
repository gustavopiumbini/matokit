#!/usr/bin/env python3
"""Baixa OPCIONALMENTE assets CC0 de fontes públicas, com manifesto de origem.

Nunca roda sozinho: o instalador NÃO chama este script. Rode manualmente quando
quiser HDRIs/texturas (Poly Haven, CC0) ou pacotes de áudio/arte CC0 (Kenney).

Uso:
  python3 scripts/fetch_cc0_assets.py --list
  python3 scripts/fetch_cc0_assets.py --dry-run polyhaven-hdri-studio
  python3 scripts/fetch_cc0_assets.py polyhaven-hdri-studio kenney-interface-sounds
  python3 scripts/fetch_cc0_assets.py --all --out assets/cc0

Fontes (verifique sempre a licença na página oficial antes de uso comercial):
  - Poly Haven: https://polyhaven.com — assets CC0; API oficial https://api.polyhaven.com
  - Kenney: https://kenney.nl — assets CC0; downloads via site/GitHub
O manifesto (manifest.json) registra fonte, URL, licença declarada e data.
"""
import argparse, json, os, sys, urllib.request, zipfile, io, datetime

CATALOG = {
    "polyhaven-hdri-studio": {
        "kind": "polyhaven", "asset_id": "photo_studio_loft_hall", "type": "hdris",
        "desc": "HDRI de estúdio (Poly Haven, CC0) — iluminação 3D",
        "license": "CC0", "source": "https://polyhaven.com/a/photo_studio_loft_hall",
    },
    "polyhaven-hdri-cidade-noite": {
        "kind": "polyhaven", "asset_id": "shanghai_bund", "type": "hdris",
        "desc": "HDRI urbano noturno (Poly Haven, CC0)",
        "license": "CC0", "source": "https://polyhaven.com/a/shanghai_bund",
    },
    "polyhaven-textura-concreto": {
        "kind": "polyhaven", "asset_id": "concrete_wall_008", "type": "textures",
        "desc": "Textura de concreto PBR (Poly Haven, CC0)",
        "license": "CC0", "source": "https://polyhaven.com/a/concrete_wall_008",
    },
    "kenney-interface-sounds": {
        "kind": "url-zip",
        "url": "https://kenney.nl/media/pages/assets/interface-sounds/23e9e1b3c9-1677589450/kenney_interface-sounds.zip",
        "desc": "Sons de interface/UI (Kenney, CC0)",
        "license": "CC0", "source": "https://kenney.nl/assets/interface-sounds",
    },
    "kenney-impact-sounds": {
        "kind": "url-zip",
        "url": "https://kenney.nl/media/pages/assets/impact-sounds/87b4d4b7a1-1677589768/kenney_impact-sounds.zip",
        "desc": "Sons de impacto (Kenney, CC0)",
        "license": "CC0", "source": "https://kenney.nl/assets/impact-sounds",
    },
    "kenney-music-jingles": {
        "kind": "url-zip",
        "url": "https://kenney.nl/media/pages/assets/music-jingles/5b4c8c4c4f-1677589896/kenney_music-jingles.zip",
        "desc": "Jingles musicais curtos (Kenney, CC0)",
        "license": "CC0", "source": "https://kenney.nl/assets/music-jingles",
    },
}

def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "matokit/fetch_cc0_assets"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def polyhaven_files(asset_id):
    """Consulta a API oficial e devolve {relpath: url} em resolução 2k quando houver."""
    data = json.loads(http_get(f"https://api.polyhaven.com/files/{asset_id}"))
    out = {}
    def walk(node, prefix=""):
        if isinstance(node, dict):
            if "url" in node and ("2k" in prefix or prefix.count("/") <= 2):
                out[prefix.strip("/") or os.path.basename(node["url"])] = node["url"]
            for k, v in node.items():
                if k not in ("url", "md5", "size"):
                    walk(v, f"{prefix}/{k}")
    walk(data)
    # prefere 2k; descarta resoluções maiores para não baixar GBs
    pref = {k: v for k, v in out.items() if "/2k/" in f"/{k}/" or "2k" in k}
    return pref or dict(list(out.items())[:12])

def fetch(name, outdir, dry_run):
    item = CATALOG[name]
    dest = os.path.join(outdir, name)
    plan = []
    if item["kind"] == "polyhaven":
        if dry_run:
            plan = [f"GET https://api.polyhaven.com/files/{item['asset_id']} (depois baixa arquivos 2k)"]
        else:
            for rel, url in polyhaven_files(item["asset_id"]).items():
                plan.append(url)
                path = os.path.join(dest, os.path.basename(url))
                os.makedirs(dest, exist_ok=True)
                print(f"  baixando {url}")
                open(path, "wb").write(http_get(url))
    else:
        plan = [item["url"]]
        if not dry_run:
            print(f"  baixando {item['url']}")
            blob = http_get(item["url"])
            os.makedirs(dest, exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                z.extractall(dest)
    return {"name": name, "desc": item["desc"], "license": item["license"],
            "source": item["source"], "downloaded_from": plan,
            "date": datetime.date.today().isoformat(), "dry_run": dry_run}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("assets", nargs="*", help="nomes do catálogo (veja --list)")
    ap.add_argument("--list", action="store_true", help="lista o catálogo e sai (sem rede)")
    ap.add_argument("--dry-run", action="store_true", help="mostra o que baixaria, sem baixar")
    ap.add_argument("--all", action="store_true", help="todos os itens do catálogo")
    ap.add_argument("--out", default="assets/cc0", help="pasta de destino (padrão: assets/cc0)")
    a = ap.parse_args()
    if a.list or (not a.assets and not a.all):
        for name, it in CATALOG.items():
            print(f"{name:32s} [{it['license']}] {it['desc']}\n{'':32s} fonte: {it['source']}")
        return 0
    names = list(CATALOG) if a.all else a.assets
    unknown = [n for n in names if n not in CATALOG]
    if unknown:
        print("desconhecido(s):", ", ".join(unknown), "— rode --list", file=sys.stderr); return 2
    entries = []
    for n in names:
        print(("dry-run: " if a.dry_run else "") + n)
        entries.append(fetch(n, a.out, a.dry_run))
    if not a.dry_run:
        os.makedirs(a.out, exist_ok=True)
        mpath = os.path.join(a.out, "manifest.json")
        old = json.load(open(mpath)) if os.path.exists(mpath) else []
        json.dump(old + entries, open(mpath, "w"), indent=2, ensure_ascii=False)
        print("manifesto:", mpath)
    else:
        print(json.dumps(entries, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
