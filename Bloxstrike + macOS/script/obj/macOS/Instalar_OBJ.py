import json, os, re, sys

sys.setrecursionlimit(5000)

paths = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs/Bloxstrike.json"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs/Bloxstrike.json"),
    os.path.expanduser("~/Downloads/fleasion/Bloxstrike.json")
]
json_path = next((p for p in paths if os.path.exists(p)), None)
if not json_path:
    print("ERROR: No se encontro Bloxstrike.json en Application Support/FleasionNT/configs")
    sys.exit(1)

obj_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

actualizados = 0

def aplicar_local(nodo, filename):
    global actualizados
    full_path = os.path.join(obj_folder, filename)
    if os.path.exists(full_path):
        nodo["mode"] = "local"
        nodo["local_path"] = full_path
        nodo.pop("with_id", None)
        nodo.pop("cdn_url", None)
        actualizados += 1
    else:
        print(f"AVISO: No se encontro {filename} en {obj_folder}")

def recorrer(n, contexto=""):
    nom = n.get("name", "")
    nl = nom.lower()

    if nom in ("CT Knife (MODEL)", "T Knife (MODEL)", "CT Gloves", "T Gloves"):
        contexto = nom

    if contexto == "CT Knife (MODEL)" and "karambit" in nl and "replace_ids" in n:
        aplicar_local(n, "karambit_ct.obj")
    elif contexto == "T Knife (MODEL)" and "karambit" in nl and "replace_ids" in n:
        aplicar_local(n, "karambit_t.obj")
    elif contexto in ("CT Gloves", "T Gloves") and "replace_ids" in n and "all skins" not in nl:
        lado = "left" if "left" in nl else ("right" if "right" in nl else "")
        if lado:
            if "driver" in nl:
                aplicar_local(n, f"driver_{lado}_fit.obj")
            elif "wrap" in nl:
                aplicar_local(n, f"wraps_{lado}_fit.obj")
            elif "operator" in nl:
                aplicar_local(n, f"operator_{lado}_fit.obj")
            elif "sport" in nl:
                aplicar_local(n, f"sport_{lado}_original.obj")

    for h in n.get("children", []):
        recorrer(h, contexto)

for r in data.get("replacement_rules", []):
    recorrer(r)

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"LISTO! Se configuraron {actualizados} modelos 3D (.obj) en modo Local desde: {obj_folder}")
