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

def activar_wears(n, elegida, en_fn=True):
    nom = n.get("name", "")
    if re.search(r"Factory New|Minimal Wear|Field-Tested|Well-Worn|Battle-Scarred", nom):
        en_fn = (desgaste_obj in nom)
    n["enabled"] = bool(elegida and en_fn)
    for h in n.get("children", []):
        activar_wears(h, elegida, en_fn)

def apagar_todo(n):
    n["enabled"] = False
    for h in n.get("children", []):
        apagar_todo(h)

def procesar(n, en_gloves=False):
    nom = n.get("name", "")
    if nom == "Gloves": en_gloves = True

    if en_gloves and re.search(rf"\b{bando_obj}\b", nom) and "children" in n:
        n["enabled"] = True
        for tipo_node in n["children"]:
            t_nom = tipo_node.get("name", "")
            es_tipo_elegido = (t_nom == tipo_guante or tipo_guante in t_nom)
            tipo_node["enabled"] = bool(es_tipo_elegido)

            if es_tipo_elegido:
                for h in tipo_node.get("children", []):
                    h_nom = h.get("name", "")
                    if h.get("mode") == "local" or h_nom.endswith(".obj") or ("->" in h_nom and "All Skins" not in h_nom):
                        h["enabled"] = True
                    elif h_nom == "All Skins (by wear)":
                        h["enabled"] = True
                        for sk in h.get("children", []):
                            es_sk = (sk.get("name", "").lower() == skin_obj.lower())
                            activar_wears(sk, es_sk, True)
            else:
                apagar_todo(tipo_node)
        return True

    return any(procesar(h, en_gloves) for h in n.get("children", []))

if any(procesar(r) for r in data.get("replacement_rules", [])):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} {tipo_guante} | {skin_obj} ({desgaste_obj}) + Modelos 3D.")
else:
    print(f"No se encontro '{tipo_guante}' en Gloves ({bando_obj}).")
