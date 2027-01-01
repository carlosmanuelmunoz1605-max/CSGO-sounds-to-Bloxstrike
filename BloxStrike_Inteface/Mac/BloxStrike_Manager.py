import os, sys, json, glob, shutil, threading, time, urllib.request, zipfile, tempfile, subprocess
import customtkinter as ctk
from PIL import Image

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# ==========================================
# CONFIGURACIÓN (Cambia solo tu usuario aquí)
# ==========================================
REPO_ZIP_URL = "https://github.com/TU_USUARIO/CSGO-sounds-to-Bloxstrike/archive/refs/heads/main.zip"
LOCAL_DEV_SOURCE = os.path.expanduser("~/Desktop/CSGO-sounds-to-Bloxstrike/BloxStrikeSource")

FLEASION_DIR = os.path.expanduser("~/Library/Application Support/FleasionNT")
CONFIGS_DIR = os.path.join(FLEASION_DIR, "configs")

INTERFACE_ROOT = os.path.join(CONFIGS_DIR, "BloxStrikeInterface")
APP_STORE_DIR = os.path.join(INTERFACE_ROOT, "BLOXSTRIKE")
SOURCE_DIR = os.path.join(INTERFACE_ROOT, "BloxStrikeSource")
STATE_FILE = os.path.join(INTERFACE_ROOT, "setup_state.json")


class BloxStrikeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("BloxStrike Skin & Sound Manager")
        self.geometry("1040x680")
        self.resizable(False, False)
        self.configure(fg_color="#0d1017")

        self.selected_skin_card = None
        self.selected_script_path = None
        self.selected_skin_label = ""
        self.photo_cache = {}

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        self.check_fleasion()

    def clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

    # ==========================================
    # PASO 0: VERIFICAR QUE EXISTA FLEASION
    # ==========================================
    def check_fleasion(self):
        if not os.path.isdir(CONFIGS_DIR):
            self.clear_container()
            card = ctk.CTkFrame(self.container, fg_color="#141821", corner_radius=18, border_width=1, border_color="#ef4444")
            card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.72, relheight=0.52)

            ctk.CTkLabel(card, text="⚠️ FLEASION NO DETECTADO", font=("Arial Black", 24), text_color="#ef4444").pack(pady=(45, 10))
            ctk.CTkLabel(
                card,
                text="No se encontró la carpeta 'configs' de FleasionNT.\nAbre Fleasion al menos una vez para que cree sus carpetas\ny luego presiona Reintentar.",
                font=("Arial", 14), text_color="#d1d5db", justify="center"
            ).pack(pady=10, padx=30)

            ctk.CTkButton(
                card, text="↻ Reintentar", width=180, height=44, font=("Arial", 15, "bold"),
                fg_color="#2563eb", hover_color="#1d4ed8", command=self.check_fleasion
            ).pack(pady=25)
        else:
            self.show_splash()

    # ==========================================
    # PASO 1: SPLASH SCREEN + DESCARGA DE GITHUB
    # ==========================================
    def show_splash(self, force_update=False):
        self.clear_container()
        frame = ctk.CTkFrame(self.container, fg_color="#141821", corner_radius=18, border_width=1, border_color="#252b3b")
        frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78, relheight=0.68)

        ctk.CTkLabel(frame, text="BLOXSTRIKE", font=("Arial Black", 44), text_color="#f5a623").pack(pady=(80, 5))
        ctk.CTkLabel(frame, text="CS:GO SOUNDS & SKINS LAUNCHER", font=("Arial", 14, "bold"), text_color="#8b95a5").pack(pady=(0, 35))

        self.status_lbl = ctk.CTkLabel(frame, text="Preparando entorno...", font=("Arial", 14), text_color="#e5e7eb")
        self.status_lbl.pack(pady=(15, 8))

        self.progress = ctk.CTkProgressBar(frame, width=520, height=12, progress_color="#f5a623")
        self.progress.set(0.05)
        self.progress.pack(pady=10)

        threading.Thread(target=self.download_and_clone, args=(force_update,), daemon=True).start()

    def set_status(self, val, text):
        self.after(0, lambda: (self.progress.set(val), self.status_lbl.configure(text=text)))

    def download_and_clone(self, force_update=False):
        os.makedirs(APP_STORE_DIR, exist_ok=True)
        os.makedirs(SOURCE_DIR, exist_ok=True)

        # Autocopia de la app dentro de BLOXSTRIKE
        self.set_status(0.12, "Guardando interfaz en FleasionNT/configs/BloxStrikeInterface/BLOXSTRIKE...")
        try:
            if getattr(sys, "frozen", False):
                app_bundle = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
                if app_bundle.endswith(".app"):
                    dst_app = os.path.join(APP_STORE_DIR, os.path.basename(app_bundle))
                    if os.path.abspath(app_bundle) != os.path.abspath(dst_app):
                        shutil.rmtree(dst_app, ignore_errors=True)
                        shutil.copytree(app_bundle, dst_app)
            else:
                src_py = os.path.abspath(__file__)
                dst_py = os.path.join(APP_STORE_DIR, os.path.basename(src_py))
                if src_py != dst_py:
                    shutil.copy2(src_py, dst_py)
        except Exception:
            pass

        ya_existe = os.path.isdir(os.path.join(SOURCE_DIR, "Bloxstrike + macOS")) and os.path.isdir(os.path.join(SOURCE_DIR, "photos skins"))

        if not ya_existe or force_update:
            try:
                # Si estás probando en tu Mac y tienes la carpeta en Desktop, la clona directo sin gastar internet
                if os.path.isdir(LOCAL_DEV_SOURCE) and not force_update:
                    self.set_status(0.45, "Clonando BloxStrikeSource local en Fleasion...")
                    shutil.copytree(LOCAL_DEV_SOURCE, SOURCE_DIR, dirs_exist_ok=True)
                else:
                    self.set_status(0.20, "Conectando con GitHub para descargar sources...")
                    tmp_dir = tempfile.mkdtemp(prefix="bloxstrike_")
                    zip_path = os.path.join(tmp_dir, "repo.zip")

                    def reporthook(blocknum, blocksize, totalsize):
                        if totalsize > 0:
                            pct = min(0.65, 0.20 + (blocknum * blocksize / totalsize) * 0.45)
                            self.set_status(pct, f"Descargando desde GitHub... {int((blocknum * blocksize / totalsize)*100)}%")

                    urllib.request.urlretrieve(REPO_ZIP_URL, zip_path, reporthook)

                    self.set_status(0.75, "Extrayendo archivos en BloxStrikeSource...")
                    with zipfile.ZipFile(zip_path, "r") as zf:
                        zf.extractall(tmp_dir)

                    extracted_root = next(os.path.join(tmp_dir, d) for d in os.listdir(tmp_dir) if os.path.isdir(os.path.join(tmp_dir, d)))
                    src_base = os.path.join(extracted_root, "BloxStrikeSource")
                    if not os.path.isdir(src_base):
                        src_base = extracted_root

                    shutil.copytree(src_base, SOURCE_DIR, dirs_exist_ok=True)
                    shutil.rmtree(tmp_dir, ignore_errors=True)

                # Copia weapon sounds a configs/weapons
                w_src = next((p for p in [
                    os.path.join(SOURCE_DIR, "weapon sounds"),
                    os.path.join(SOURCE_DIR, "Bloxstrike + macOS", "weapon sounds")
                ] if os.path.isdir(p)), None)
                if w_src:
                    shutil.copytree(w_src, os.path.join(CONFIGS_DIR, "weapons"), dirs_exist_ok=True)

                self.set_status(1.0, "¡Sources listos!")
                time.sleep(0.4)
            except Exception as e:
                self.set_status(0.0, f"Error al descargar: {e}")
                return
        else:
            self.set_status(1.0, "¡Sources verificados!")
            time.sleep(0.3)

        setup_ok = os.path.exists(STATE_FILE) and os.path.exists(os.path.join(CONFIGS_DIR, "Bloxstrike.json"))
        self.after(0, self.show_main_menu if (setup_ok and not force_update) else self.show_setup_wizard)

    # ==========================================
    # PASO 2: INSTALACIÓN PRIMERA VEZ
    # ==========================================
    def show_setup_wizard(self):
        self.clear_container()
        ctk.CTkLabel(self.container, text="Configuración Inicial", font=("Arial Black", 26), text_color="#ffffff").pack(pady=(45, 5))
        ctk.CTkLabel(self.container, text="Instala la configuración base y los modelos 3D en Fleasion", font=("Arial", 14), text_color="#9ca3af").pack(pady=(0, 30))

        card = ctk.CTkFrame(self.container, fg_color="#141821", corner_radius=16, border_width=1, border_color="#252b3b")
        card.pack(padx=130, pady=10, fill="x")

        jsons = [j for j in glob.glob(os.path.join(SOURCE_DIR, "Bloxstrike + macOS", "*.json")) + glob.glob(os.path.join(SOURCE_DIR, "*.json")) if not j.endswith("json_meta.json")]
        json_name = os.path.basename(jsons[0]) if jsons else "Bloxstrike.json"

        self.wiz_status = ctk.CTkLabel(card, text=f"Archivo detectado: {json_name}", font=("Arial", 14, "bold"), text_color="#f5a623")
        self.wiz_status.pack(pady=(25, 18))

        self.btn_step1 = ctk.CTkButton(card, text="1. Instalar Bloxstrike.json y Sonidos", height=48, font=("Arial", 15, "bold"), fg_color="#2563eb", hover_color="#1d4ed8", command=self.run_step1)
        self.btn_step1.pack(pady=10, padx=50, fill="x")

        self.btn_step2 = ctk.CTkButton(card, text="2. Instalar Modelos 3D (.obj)", height=48, font=("Arial", 15, "bold"), state="disabled", fg_color="#059669", hover_color="#047857", command=self.run_step2)
        self.btn_step2.pack(pady=(12, 30), padx=50, fill="x")

    def run_step1(self):
        self.btn_step1.configure(state="disabled", text="Instalando...")
        threading.Thread(target=self._do_step1, daemon=True).start()

    def _do_step1(self):
        mac_dir = os.path.join(SOURCE_DIR, "Bloxstrike + macOS")
        inst_py = os.path.join(mac_dir, "Instalar_macOS.py")
        if os.path.exists(inst_py):
            subprocess.run(["python3", inst_py], check=False)
        else:
            jsons = [j for j in glob.glob(os.path.join(mac_dir, "*.json")) + glob.glob(os.path.join(SOURCE_DIR, "*.json")) if not j.endswith("json_meta.json")]
            if jsons:
                shutil.copy2(jsons[0], os.path.join(CONFIGS_DIR, "Bloxstrike.json"))
        self.after(0, lambda: (
            self.wiz_status.configure(text="✓ Bloxstrike.json instalado", text_color="#34d399"),
            self.btn_step1.configure(text="✓ Paso 1 Listo"),
            self.btn_step2.configure(state="normal")
        ))

    def run_step2(self):
        self.btn_step2.configure(state="disabled", text="Instalando modelos .obj...")
        threading.Thread(target=self._do_step2, daemon=True).start()

    def _do_step2(self):
        obj_py = os.path.join(SOURCE_DIR, "Bloxstrike + macOS", "script", "obj", "macOS", "Instalar_OBJ.py")
        if os.path.exists(obj_py):
            subprocess.run(["python3", obj_py], check=False)
        with open(STATE_FILE, "w") as f:
            json.dump({"installed": True}, f)
        self.after(0, self.show_main_menu)

    # ==========================================
    # PASO 3: MENÚ PRINCIPAL (ARMAS vs CUSTOM SKYS)
    # ==========================================
    def show_main_menu(self):
        self.clear_container()
        top = ctk.CTkFrame(self.container, fg_color="#141821", height=64, corner_radius=0)
        top.pack(fill="x")
        ctk.CTkLabel(top, text="BLOXSTRIKE INVENTORY", font=("Arial Black", 20), text_color="#f5a623").pack(side="left", padx=25, pady=15)
        ctk.CTkButton(top, text="↻ Actualizar desde GitHub", width=180, height=34, fg_color="#1f2937", hover_color="#374151", command=lambda: self.show_splash(force_update=True)).pack(side="right", padx=25)

        ctk.CTkLabel(self.container, text="¿Qué deseas personalizar?", font=("Arial", 22, "bold"), text_color="#ffffff").pack(pady=(35, 5))
        ctk.CTkLabel(self.container, text="Explora el catálogo visual y equipa tus skins con un clic", font=("Arial", 13), text_color="#9ca3af").pack(pady=(0, 30))

        grid = ctk.CTkFrame(self.container, fg_color="transparent")
        grid.pack(expand=True, fill="both", padx=90, pady=(0, 70))
        grid.columnconfigure((0, 1), weight=1)
        grid.rowconfigure(0, weight=1)

        ctk.CTkButton(
            grid, text="🔫\n\nARMAS & EQUIPAMIENTO\n\nRifles • Pistols • SMGs • Heavy • Knives • Gloves",
            font=("Arial", 18, "bold"), fg_color="#161b26", hover_color="#1f2636",
            border_width=2, border_color="#f5a623", corner_radius=18,
            command=self.show_categories
        ).grid(row=0, column=0, padx=20, pady=10, sticky="nsew")

        ctk.CTkButton(
            grid, text="🌌\n\nCUSTOM SKYS\n\nCielos Personalizados",
            font=("Arial", 18, "bold"), fg_color="#161b26", hover_color="#1f2636",
            border_width=2, border_color="#3b82f6", corner_radius=18,
            command=lambda: self.show_skins_gallery("Custom Skyboxes", os.path.join(SOURCE_DIR, "Bloxstrike + macOS", "script", "Skyboxes"), "MAIN")
        ).grid(row=0, column=1, padx=20, pady=10, sticky="nsew")

    # ==========================================
    # PASO 4: CATEGORÍAS -> ARMAS -> GALERÍA DE SKINS
    # ==========================================
    def _script_root(self):
        return os.path.join(SOURCE_DIR, "Bloxstrike + macOS", "script")

    def show_categories(self):
        self.clear_container()
        self._build_navbar("Categorías", self.show_main_menu)
        cats = [
            ("Rifles", "🎯", "AK-47, M4A4, M4A1-S, AWP, AUG..."),
            ("Pistols", "🔫", "Desert Eagle, USP-S, Glock-18, P250..."),
            ("SMGs", "⚡", "MP9, MAC-10, MP5-SD, UMP-45, P90..."),
            ("Heavy", "💥", "Nova, XM1014, MAG-7, Sawed-Off, Negev..."),
            ("Knives", "🗡️", "Karambit, Butterfly, M9 Bayonet, Skeleton..."),
            ("Gloves", "🧤", "Operator, Sport, Driver, Hand Wraps (CT / T)")
        ]
        grid = ctk.CTkFrame(self.container, fg_color="transparent")
        grid.pack(expand=True, fill="both", padx=60, pady=25)
        grid.columnconfigure((0, 1, 2), weight=1)
        grid.rowconfigure((0, 1), weight=1)

        sroot = self._script_root()
        for idx, (cat_name, icon, desc) in enumerate(cats):
            real_cat = "Knifes" if (cat_name == "Knives" and os.path.isdir(os.path.join(sroot, "Knifes"))) else cat_name
            r, c = divmod(idx, 3)
            ctk.CTkButton(
                grid, text=f"{icon}\n\n{cat_name.upper()}\n\n{desc}",
                font=("Arial", 15, "bold"), fg_color="#161b26", hover_color="#212838",
                border_width=1, border_color="#2e364a", corner_radius=14,
                command=lambda rc=real_cat: self.show_weapons(rc)
            ).grid(row=r, column=c, padx=14, pady=14, sticky="nsew")

    def show_weapons(self, category):
        self.clear_container()
        self._build_navbar(f"Categoría: {category}", self.show_categories)
        cat_dir = os.path.join(self._script_root(), category)

        if category == "Gloves":
            weapons_paths = []
            for side in ["CT", "T"]:
                s_dir = os.path.join(cat_dir, side)
                if os.path.isdir(s_dir):
                    for gtype in sorted(os.listdir(s_dir)):
                        if os.path.isdir(os.path.join(s_dir, gtype)):
                            weapons_paths.append((f"{side} - {gtype}", os.path.join(s_dir, gtype)))
        else:
            weapons = sorted([d for d in os.listdir(cat_dir) if os.path.isdir(os.path.join(cat_dir, d))]) if os.path.isdir(cat_dir) else []
            weapons_paths = [(w, os.path.join(cat_dir, w)) for w in weapons]

        scroll = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        scroll.pack(expand=True, fill="both", padx=50, pady=20)
        scroll.columnconfigure((0, 1, 2, 3), weight=1)

        for idx, (w_label, w_path) in enumerate(weapons_paths):
            r, c = divmod(idx, 4)
            ctk.CTkButton(
                scroll, text=w_label, height=76, font=("Arial", 15, "bold"),
                fg_color="#161b26", hover_color="#232b3d", border_width=1, border_color="#30394f",
                corner_radius=12,
                command=lambda lbl=w_label, p=w_path, cat=category: self.show_skins_gallery(lbl, p, cat)
            ).grid(row=r, column=c, padx=10, pady=10, sticky="nsew")

    def show_skins_gallery(self, weapon_label, weapon_dir, back_category):
        self.clear_container()
        self.selected_skin_card = None
        self.selected_script_path = None
        back_fn = self.show_main_menu if back_category == "MAIN" else lambda: self.show_weapons(back_category)
        self._build_navbar(f"{weapon_label} — Skins", back_fn)

        skins = sorted([d for d in os.listdir(weapon_dir) if os.path.isdir(os.path.join(weapon_dir, d))]) if os.path.isdir(weapon_dir) else []
        photos_dir = os.path.join(SOURCE_DIR, "photos skins")
        all_photos = os.listdir(photos_dir) if os.path.isdir(photos_dir) else []

        scroll = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        scroll.pack(expand=True, fill="both", padx=40, pady=(15, 5))
        scroll.columnconfigure((0, 1, 2), weight=1)

        for idx, sk in enumerate(skins):
            r, c = divmod(idx, 3)
            script_file = os.path.join(weapon_dir, sk, f"{sk}.py")
            card = ctk.CTkFrame(scroll, fg_color="#161b26", corner_radius=12, border_width=2, border_color="#252c3d")
            card.grid(row=r, column=c, padx=12, pady=12, sticky="nsew")

            img_widget = self._find_skin_image(weapon_label, sk, photos_dir, all_photos)
            if img_widget:
                lbl_img = ctk.CTkLabel(card, image=img_widget, text="")
            else:
                lbl_img = ctk.CTkLabel(card, text="Sin vista previa", width=220, height=130, fg_color="#0f1219", corner_radius=8, text_color="#6b7280")
            lbl_img.pack(padx=12, pady=(12, 6))

            lbl_name = ctk.CTkLabel(card, text=sk, font=("Arial", 14, "bold"), text_color="#f3f4f6")
            lbl_name.pack(pady=(0, 10))

            for w in (card, lbl_img, lbl_name):
                w.bind("<Button-1>", lambda e, crd=card, sp=script_file, sn=sk: self.select_skin(crd, sp, sn))

        bottom = ctk.CTkFrame(self.container, fg_color="#141821", height=74, corner_radius=0)
        bottom.pack(fill="x", side="bottom")
        self.sel_info_lbl = ctk.CTkLabel(bottom, text="Haz clic en una skin para seleccionarla", font=("Arial", 14), text_color="#9ca3af")
        self.sel_info_lbl.pack(side="left", padx=30, pady=20)
        self.btn_equip = ctk.CTkButton(
            bottom, text="SELECCIONAR SKIN", width=220, height=44, font=("Arial", 15, "bold"),
            fg_color="#16a34a", hover_color="#15803d", state="disabled",
            command=self.equip_selected_skin
        )
        self.btn_equip.pack(side="right", padx=30, pady=15)

    def _find_skin_image(self, weapon, skin, photos_dir, all_photos):
        key_s = "".join(ch for ch in skin.lower() if ch.isalnum())
        key_w = "".join(ch for ch in weapon.lower() if ch.isalnum())
        if len(key_s) < 2:
            return None
        match_fn = None
        for fn in all_photos:
            if not fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                continue
            clean = "".join(ch for ch in os.path.splitext(fn)[0].lower() if ch.isalnum())
            if key_w in clean and key_s in clean:
                match_fn = fn
                break
        if not match_fn:
            for fn in all_photos:
                if not fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                clean = "".join(ch for ch in os.path.splitext(fn)[0].lower() if ch.isalnum())
                if key_s in clean:
                    match_fn = fn
                    break
        if match_fn:
            full_p = os.path.join(photos_dir, match_fn)
            if full_p not in self.photo_cache:
                pil_img = Image.open(full_p)
                pil_img.thumbnail((220, 130))
                self.photo_cache[full_p] = ctk.CTkImage(pil_img, size=pil_img.size)
            return self.photo_cache[full_p]
        return None

    def select_skin(self, card, script_path, skin_name):
        if self.selected_skin_card:
            self.selected_skin_card.configure(border_color="#252c3d", fg_color="#161b26")
        card.configure(border_color="#f5a623", fg_color="#1e2536")
        self.selected_skin_card = card
        self.selected_script_path = script_path
        self.selected_skin_label = skin_name
        self.sel_info_lbl.configure(text=f"Skin seleccionada: {skin_name}", text_color="#ffffff")
        self.btn_equip.configure(state="normal", text=f"EQUIPAR {skin_name.upper()}")

    def equip_selected_skin(self):
        if not self.selected_script_path or not os.path.exists(self.selected_script_path):
            self.sel_info_lbl.configure(text="Error: Script no encontrado.", text_color="#ef4444")
            return
        subprocess.run(["python3", self.selected_script_path], check=False)
        self.sel_info_lbl.configure(text=f"✓ ¡{self.selected_skin_label} equipada en Fleasion!", text_color="#34d399")

    def _build_navbar(self, title_text, back_command):
        nav = ctk.CTkFrame(self.container, fg_color="#141821", height=60, corner_radius=0)
        nav.pack(fill="x")
        ctk.CTkButton(nav, text="← Volver", width=100, height=34, fg_color="#1f2937", hover_color="#374151", command=back_command).pack(side="left", padx=20, pady=13)
        ctk.CTkLabel(nav, text=title_text, font=("Arial", 18, "bold"), text_color="#ffffff").pack(side="left", padx=10)


if __name__ == "__main__":
    app = BloxStrikeApp()
    app.mainloop()
