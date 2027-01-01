import json, os, re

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
    exit(1)

dl_dir = os.path.expanduser("~/Downloads")

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

def arreglar_obj(n):
    lp = n.get("local_path", "")
    if lp.lower().endswith(".obj"):
        fname = os.path.basename(lp.replace("\\", "/"))
        cand = os.path.join(dl_dir, fname)
        if os.path.exists(cand):
            n["local_path"] = cand
    for h in n.get("children", []):
        arreglar_obj(h)

def activar_arbol(n, activar, elegida):
    nom = n.get("name", "")
    es_wear = bool(re.search(r"Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred", nom))
    if es_wear:
        n["enabled"] = bool(activar and elegida and (desgaste_obj in nom))
    else:
        n["enabled"] = bool(activar and elegida)
    for h in n.get("children", []):
        activar_arbol(h, activar, elegida)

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
                    activar_arbol(skin, True, skin_obj.lower() in skin.get("name", "").lower())
            else:
                activar_arbol(h, True, skin_obj.lower() in h.get("name", "").lower())
        return True
    for h in n.get("children", []):
        if buscar_arma(h, bando): return True
    return False

ok = False
for r in data.get("replacement_rules", []):
    arreglar_obj(r)
    if buscar_arma(r, ""): ok = True

if ok:
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} {arma_obj} | {skin_obj} ({desgaste_obj}) y rutas .obj actualizadas a Downloads.")
else:
    print(f"No se encontro '{arma_obj}' en Bloxstrike.json")