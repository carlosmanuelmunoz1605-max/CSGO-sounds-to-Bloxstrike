import json, os, re, sys

sys.setrecursionlimit(5000)
tipo_guante = "Driver Gloves (Model missing)"
skin_obj = "Midnight Weave"
bando_obj = "CT"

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

def procesar(n, en_gloves=False):
    nom = n.get("name", "")
    if nom == "Skins":
        n["enabled"] = True
    if nom == "Gloves":
        n["enabled"] = True
        en_gloves = True

    if en_gloves and (nom == bando_obj or re.search(rf"\b{bando_obj}\b", nom)) and "children" in n:
        n["enabled"] = True
        for t_node in n["children"]:
            t_nom = t_node.get("name", "")
            t_base = re.sub(r'\s*\(.*?\)', '', t_nom).strip().lower()
            target_base = re.sub(r'\s*\(.*?\)', '', tipo_guante).strip().lower()
            es_t = (t_base == target_base)
            t_node["enabled"] = bool(es_t)

            if es_t:
                for h in t_node.get("children", []):
                    if "all skins" not in h.get("name", "").lower():
                        set_all(h, True)
                    else:
                        h["enabled"] = True
                        for sk in h.get("children", []):
                            es_sk = (sk.get("name", "").strip().lower() == skin_obj.lower())
                            set_all(sk, es_sk)
            else:
                set_all(t_node, False)
        return True

    return any(procesar(h, en_gloves) for h in n.get("children", []))

if any(procesar(r) for r in data.get("replacement_rules", [])):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} {tipo_guante} | {skin_obj} (todas las piezas + Modelos 3D).")
else:
    print(f"No se encontro '{tipo_guante}' en Gloves ({bando_obj}).")
