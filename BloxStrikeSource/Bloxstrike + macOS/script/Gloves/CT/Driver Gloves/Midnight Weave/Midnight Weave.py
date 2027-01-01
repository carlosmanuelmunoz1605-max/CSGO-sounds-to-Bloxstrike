import json, os, re, sys

sys.setrecursionlimit(5000)
tipo_guante = "Driver Gloves (Model missing)"
skin_obj = "Midnight Weave"
bando_obj = "CT"
desgaste_obj = "Factory New"

paths = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs/Bloxstrike.json"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs/Bloxstrike.json"),
    os.path.expanduser("~/Downloads/fleasion/Bloxstrike.json")
]
json_path = next((p for p in paths if os.path.exists(p)), None)
if not json_path:
    print("ERROR: No se encontro Bloxstrike.json")
    sys.exit(1)

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

def set_all(n, val):
    n["enabled"] = bool(val)
    for h in n.get("children", []):
        set_all(h, val)

def activar_wears(n, elegida, en_fn=True):
    nom = n.get("name", "")
    if re.search(r"Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred", nom):
        en_fn = (desgaste_obj in nom)
    n["enabled"] = bool(elegida and en_fn)
    for h in n.get("children", []):
        activar_wears(h, elegida, en_fn)

def procesar(n, en_gloves=False):
    nom = n.get("name", "")
    if nom in ("Skins", "Gloves"):
        n["enabled"] = True
    if nom == "Gloves":
        en_gloves = True

    if en_gloves and nom in (bando_obj, f"{bando_obj} Gloves") and "children" in n:
        n["enabled"] = True
        t_clean = re.sub(r'\s*\(.*?\)', '', tipo_guante).strip().lower().rstrip('s')

        for t_node in n["children"]:
            t_nom = t_node.get("name", "")
            n_clean = re.sub(r'\s*\(.*?\)', '', t_nom).strip().lower().rstrip('s')
            es_t = (t_clean == n_clean)
            t_node["enabled"] = bool(es_t)

            if es_t:
                for h in t_node.get("children", []):
                    h_nom = h.get("name", "").lower()
                    if "whiteout" in h_nom or "default" in h_nom:
                        set_all(h, False)
                    elif h.get("mode") == "local" or ".obj" in h_nom or "left ->" in h_nom or "right ->" in h_nom:
                        set_all(h, True)
                    elif "all skins" in h_nom:
                        h["enabled"] = True
                        for sk in h.get("children", []):
                            activar_wears(sk, sk.get("name", "").strip().lower() == skin_obj.lower(), True)
                    else:
                        activar_wears(h, h.get("name", "").strip().lower() == skin_obj.lower(), True)
            else:
                set_all(t_node, False)
        return True

    return any(procesar(h, en_gloves) for h in n.get("children", []))

if any(procesar(r) for r in data.get("replacement_rules", [])):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} -> {tipo_guante} | {skin_obj} ({desgaste_obj}).")
else:
    print(f"No se encontro '{bando_obj}' en Gloves.")
