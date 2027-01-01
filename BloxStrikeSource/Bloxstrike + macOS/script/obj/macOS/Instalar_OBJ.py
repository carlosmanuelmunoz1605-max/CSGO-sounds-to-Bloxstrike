import json, os, sys

sys.setrecursionlimit(5000)

paths = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs/Bloxstrike.json"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs/Bloxstrike.json"),
    os.path.expanduser("~/Downloads/fleasion/Bloxstrike.json")
]
json_path = next((p for p in paths if os.path.exists(p)), None)
if not json_path:
    print("ERROR: No se encontro Bloxstrike.json")
    sys.exit(1)

obj_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

actualizados = 0

def set_obj(nodo, fn):
    global actualizados
    full_p = os.path.join(obj_folder, fn)
    if os.path.exists(full_p):
        nodo["mode"] = "local"
        nodo["local_path"] = full_p
        nodo.pop("with_id", None)
        nodo.pop("cdn_url", None)
        actualizados += 1

def recorrer(n, ctx=""):
    nom = n.get("name", "")
    nl = nom.lower()
    if nom in ("CT Knife (MODEL)", "T Knife (MODEL)", "Gloves"):
        ctx = nom

    if ctx == "CT Knife (MODEL)" and "karambit" in nl and "replace_ids" in n:
        set_obj(n, "karambit_ct.obj")
    elif ctx == "T Knife (MODEL)" and "karambit" in nl and "replace_ids" in n:
        set_obj(n, "karambit_t.obj")
    elif ctx == "Gloves" and "replace_ids" in n:
        lado = "left" if "left" in nl else ("right" if "right" in nl else "")
        if lado:
            if "driver" in nl: set_obj(n, f"driver_{lado}_fit.obj")
            elif "wrap" in nl: set_obj(n, f"wraps_{lado}_fit.obj")
            elif "operator" in nl: set_obj(n, f"operator_{lado}_fit.obj")
            elif "sport" in nl: set_obj(n, f"sport_{lado}_original.obj")

    for h in n.get("children", []):
        recorrer(h, ctx)

for r in data.get("replacement_rules", []):
    recorrer(r)

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"LISTO! Se actualizaron {actualizados} modelos 3D (.obj) de cuchillos y guantes (CT y T).")
