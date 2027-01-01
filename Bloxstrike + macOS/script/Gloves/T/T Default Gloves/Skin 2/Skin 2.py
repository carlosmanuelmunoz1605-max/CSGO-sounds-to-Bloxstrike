import json, os, re, sys

sys.setrecursionlimit(5000)

tipo_guante = "T Default Gloves"
skin_obj = "Skin 2"
bando_obj = "T"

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

def set_all(n, val):
    n["enabled"] = bool(val)
    for h in n.get("children", []):
        set_all(h, val)

def procesar(n, bando="", en_skins=False, en_gloves=False):
    nom = n.get("name", "")
    if nom == "Skins": en_skins = True
    if en_skins and nom == "Gloves": en_gloves = True
    if en_gloves and (nom == "CT" or re.search(r"\bCT\b", nom)): bando = "CT"
    elif en_gloves and (nom == "T" or re.search(r"\bT\b", nom)): bando = "T"

    if en_gloves and bando == bando_obj and (tipo_guante.lower() in nom.lower()) and "children" in n:
        n["enabled"] = True
        for sk in n["children"]:
            es_sk = (skin_obj.lower() in sk.get("name", "").lower())
            set_all(sk, es_sk)
        return True

    return any(procesar(h, bando, en_skins, en_gloves) for h in n.get("children", []))

ok = any(procesar(r) for r in data.get("replacement_rules", []))
if ok:
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Activado {bando_obj} {tipo_guante} | {skin_obj}.")
else:
    print(f"No se encontro '{tipo_guante}' en Skins > Gloves.")
