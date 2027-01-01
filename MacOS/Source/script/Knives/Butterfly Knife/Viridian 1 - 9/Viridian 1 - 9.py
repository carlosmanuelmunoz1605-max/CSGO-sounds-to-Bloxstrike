import json, os, re, sys

sys.setrecursionlimit(5000)

arma_obj = "Butterfly Knife"
skin_obj = "Viridian 1 - 9"
bando_obj = ""
es_cuchillo = "1"
desgaste_obj = "Factory New"

paths = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs/Bloxstrike.json"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs/Bloxstrike.json"),
    os.path.expanduser("~/Downloads/fleasion/Bloxstrike.json")
]
json_path = next((p for p in paths if os.path.exists(p)), None)
if not json_path:
    print("ERROR: No se encontro Bloxstrike.json en Application Support/FleasionNT/configs")
    sys.exit(1)

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

def es_sonido(n):
    return n.get("local_path", "").lower().endswith((".wav", ".mp3", ".ogg"))

def activar_arbol(n, activar, elegida, en_fn=True):
    if es_sonido(n):
        return
    nom = n.get("name", "")
    if re.search(r"Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred", nom):
        en_fn = (desgaste_obj in nom)
    n["enabled"] = bool(activar and elegida and en_fn)
    for h in n.get("children", []):
        activar_arbol(h, activar, elegida, en_fn)

def buscar_arma(n, bando=""):
    nom = n.get("name", "")
    if nom == "CT" or re.search(r"\bCT\b", nom): bando = "CT"
    elif nom == "T" or re.search(r"\bT\b", nom): bando = "T"

    if es_cuchillo == "1" and nom == f"{bando_obj} Knife (MODEL)":
        m_name = re.sub(r" Knife$", "", arma_obj)
        for m in n.get("children", []):
            if m.get("name", "").startswith(f"{bando_obj} Knife ->"):
                m["enabled"] = (m_name in m.get("name", ""))

    ok_bando = (bando_obj == "" or bando == bando_obj)
    if ok_bando and (nom == arma_obj or arma_obj in nom) and "(MODEL)" not in nom and "children" in n:
        n["enabled"] = True
        for h in n["children"]:
            if h.get("name") == "All Skins (by wear)":
                h["enabled"] = True
                for skin in h.get("children", []):
                    activar_arbol(skin, True, skin_obj.lower() in skin.get("name", "").lower(), True)
            else:
                activar_arbol(h, True, skin_obj.lower() in h.get("name", "").lower(), True)
        return True
    for h in n.get("children", []):
        if buscar_arma(h, bando): return True
    return False

ok = any(buscar_arma(r, "") for r in data.get("replacement_rules", []))
if ok:
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} {arma_obj} | {skin_obj} ({desgaste_obj}).")
else:
    print(f"No se encontro '{arma_obj}' en Bloxstrike.json")
