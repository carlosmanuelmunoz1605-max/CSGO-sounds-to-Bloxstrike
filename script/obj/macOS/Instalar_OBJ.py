import json, os

paths = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs/Bloxstrike.json"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs/Bloxstrike.json"),
    os.path.expanduser("~/Downloads/fleasion/Bloxstrike.json")
]
json_path = next((p for p in paths if os.path.exists(p)), None)
if not json_path:
    print("ERROR: No se encontro Bloxstrike.json en Application Support/FleasionNT/configs")
    exit(1)

obj_folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

actualizados = 0
def actualizar_obj(n):
    global actualizados
    lp = n.get("local_path", "")
    if lp.lower().endswith(".obj"):
        fn = os.path.basename(lp.replace("\\", "/"))
        cand = os.path.join(obj_folder, fn)
        if os.path.exists(cand):
            n["local_path"] = cand
            actualizados += 1
    for h in n.get("children", []):
        actualizar_obj(h)

for r in data.get("replacement_rules", []):
    actualizar_obj(r)

if actualizados > 0:
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"LISTO! Se actualizaron {actualizados} rutas de archivos .obj hacia: {obj_folder}")
else:
    print(f"AVISO: No se encontraron archivos .obj coincidentes dentro de {obj_folder}")