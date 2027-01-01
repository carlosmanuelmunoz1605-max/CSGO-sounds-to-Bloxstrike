import json, os, shutil, zipfile

base_dir = os.path.dirname(os.path.abspath(__file__))

cfg_candidates = [
    os.path.expanduser("~/Library/Application Support/FleasionNT/configs"),
    os.path.expanduser("~/Library/Application Support/Fleasion/configs"),
    os.path.expanduser("~/Downloads/fleasion")
]
cfg_dir = next((p for p in cfg_candidates if os.path.exists(p)), cfg_candidates[0])
os.makedirs(cfg_dir, exist_ok=True)

w_src = os.path.join(base_dir, "weapons")
w_zip = os.path.join(base_dir, "weapons.zip")
if not os.path.exists(w_src) and os.path.exists(w_zip):
    print("Extrayendo weapons.zip...")
    with zipfile.ZipFile(w_zip, "r") as z:
        z.extractall(base_dir)

if not os.path.exists(w_src):
    print("ERROR: No se encontro la carpeta 'weapons' junto a Instalar_macOS.py")
    exit(1)

w_dst = os.path.join(cfg_dir, "weapons")
if os.path.exists(w_dst):
    shutil.rmtree(w_dst)
shutil.copytree(w_src, w_dst)
print(f"Sonidos copiados a: {w_dst}")

json_files = [f for f in os.listdir(base_dir) if f.endswith(".json")]
if not json_files:
    print("ERROR: No se encontro ningun archivo .json base en 'Bloxstrike + macOS'")
    exit(1)

src_json = os.path.join(base_dir, json_files[0])
print(f"Vinculando sonidos en {json_files[0]}...")

with open(src_json, "r", encoding="utf-8") as f:
    data = json.load(f)

armas = {
    'butterfly knife':'knife_flick', 'skeleton knife':'knife_ursus', 'stiletto knife':'knife_stilleto',
    'desert eagle':'deagle', 'dual berettas':'elite', 'r8 revolver':'revolver',
    'flip knife':'knife_flip', 'gut knife':'knife_bowie', 'm9 bayonet':'knife',
    'five-seven':'fiveseven', 'he grenade':'hegrenade', 'incendiary':'incgrenade',
    'sawed-off':'sawedoff', 'flashbang':'flashbang', 'pp-bizon':'bizon',
    'ct knife':'knife', 'karambit':'knife', 't knife':'knife', 'molotov':'molotov',
    'scar-20':'scar20', 'sg 553':'sg556', 'ssg 08':'ssg08', 'ump-45':'ump45',
    'xm1014':'xm1014', 'ak-47':'ak47', 'deagle':'deagle', 'famas':'famas',
    'galil':'galilar', 'glock':'glock18', 'mac-10':'mac10', 'mag-7':'mag7',
    'negev':'negev', 'p2000':'hkp2000', 'smoke':'smokegrenade', 'tec-9':'tec9',
    'ak47':'ak47', 'bizon':'bizon', 'cz75':'cz75a', 'decoy':'decoy',
    'flash':'flashbang', 'g3sg1':'g3sg1', 'm4a1':'m4a1', 'm4a4':'m4a1',
    'm249':'m249', 'nova':'nova', 'p250':'p250', 'zeus':'taser',
    'aug':'aug', 'awp':'awp', 'bomb':'c4', 'frag':'hegrenade',
    'mp5':'mp5', 'mp7':'mp7', 'mp9':'mp9', 'p90':'p90', 'usp':'usp', 'c4':'c4'
}

acciones = [
    ('mag in right', ['rightclipin','clipin']), ('mag in left', ['leftclipin','clipin']),
    ('shoot', ['taser','_01.','-1.']), ('fire', ['_01.','-1.','fire','burn','ignite']),
    ('mag out', ['clipout']), ('mag in', ['clipin','addammo']),
    ('bolt forward', ['boltforward','boltrelease','slideforward']),
    ('bolt release', ['boltforward','boltrelease','slideforward']),
    ('bolt back', ['boltback','boltpull','slideback']),
    ('bolt pull', ['boltback','boltpull','slideback']),
    ('pull back', ['boltback','boltpull','slideback']),
    ('bolt', ['boltback','boltpull','boltforward','slide']),
    ('equip', ['draw','deploy']), ('draw', ['draw','deploy']),
    ('flip', ['twirl','flip','lookat','inspect','draw']),
    ('inspect', ['lookat','inspect','twirl']),
    ('handling', ['handling','lookat','inspect','draw']),
    ('tap', ['hit','cliphit','clipin']), ('pump', ['pump']),
    ('insert', ['insertshell','insert']), ('chain', ['chain']),
    ('cover up', ['coverup']), ('cover down', ['coverdown']),
    ('prepare', ['prepare','hammer','draw']),
    ('side release', ['siderelease','clipout']), ('side in', ['sidein','clipin','draw']),
    ('hammer', ['hammer','prepare']), ('screw on1', ['screw_1']),
    ('screw on2', ['screw_2']), ('screw on3', ['screw_3']),
    ('screw on4', ['screw_4']), ('screw on5', ['screw_5']),
    ('screw on end', ['screw_on_start','screw_off_end']),
    ('silencer', ['silencer_01','silencer_on']),
    ('start', ['pinpull','pullpin','draw']), ('clip', ['pinpull','pullpin','draw']),
    ('throw', ['throw']), ('bounce', ['bounce','hit']),
    ('boom', ['explode']), ('explosion', ['explode']),
    ('flashed', ['explode']), ('flash', ['explode']),
    ('plant', ['plant']), ('defus', ['disarm','defuse']), ('beep', ['beep']),
    ('hit one', ['hit1','hit_01','slash1','slash']),
    ('hit two', ['hit2','hit_02','slash2','slash']),
    ('hit three', ['hit3','hit_03','hit1','slash']),
    ('back stab', ['stab']), ('zoom out', ['zoom_out']), ('zoom', ['zoom_in','zoom'])
]

def buscar_local(carpeta, pistas):
    ruta = os.path.join(w_dst, carpeta)
    if not os.path.isdir(ruta):
        return None
    files = sorted(f for f in os.listdir(ruta) if f.lower().endswith((".mp3", ".ogg", ".wav")))
    for p in pistas:
        for fn in files:
            if p in fn.lower():
                return os.path.join(ruta, fn)
    return None

total = 0
def procesar(nodo, arma=None, en_anim=False, en_skins=False):
    global total
    nl = nodo.get("name", "").lower()
    if "anim" in nl:
        en_anim = True
    if nl == "skins":
        en_skins = True
    if en_anim or en_skins:
        return

    for k, v in armas.items():
        if k in nl:
            arma = v
            break

    if "children" in nodo:
        for h in nodo["children"]:
            procesar(h, arma, en_anim, en_skins)
    elif arma and "replace_ids" in nodo:
        for acc, pistas in acciones:
            if acc in nl:
                rel = buscar_local(arma, pistas)
                if rel:
                    nodo["mode"] = "local"
                    nodo["local_path"] = rel
                    nodo["enabled"] = True
                    nodo.pop("cdn_url", None)
                    nodo.pop("with_id", None)
                    total += 1
                break

for r in data.get("replacement_rules", []):
    procesar(r)

out_file = os.path.join(cfg_dir, "Bloxstrike.json")
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print(f"INSTALACION COMPLETA! Se vincularon {total} sonidos en: {out_file}")
