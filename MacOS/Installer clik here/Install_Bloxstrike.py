import os
import re
import sys
import json
import time
import shutil
import urllib.parse
import tempfile
import threading
import subprocess
from pathlib import Path

# Rutas dinamicas basadas en donde el usuario ejecute este script (Descargas, Escritorio, etc.)
SCRIPT_DIR = Path(__file__).resolve().parent
MACOS_ROOT = SCRIPT_DIR.parent
REPO_ROOT = MACOS_ROOT.parent

# Rutas de FleasionNT
FLEASION_DIR = Path.home() / "Library" / "Application Support" / "FleasionNT"
CONFIGS_DIR = FLEASION_DIR / "configs"
DEST_ROOT = CONFIGS_DIR / "MacOS"
DEST_INTERFACE = DEST_ROOT / "Interface"
DEST_SOURCE = DEST_ROOT / "Source"
DEST_APP_DIR = DEST_ROOT / "app"
APP_NAME = "BloxStrike_Manager.app"


def ensure_dependencies():
    required = ["customtkinter", "pillow", "pyinstaller"]
    missing = []
    for pkg in required:
        mod_name = "PIL" if pkg == "pillow" else ("PyInstaller" if pkg == "pyinstaller" else pkg)
        try:
            __import__(mod_name)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[BloxStrike] Instalando dependencias: {', '.join(missing)}...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", "pip", "-q"],
            check=False,
        )
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", *missing],
            check=True,
        )


APP_SOURCE_CODE = r"""import os
import re
import sys
import json
import time
import shutil
import urllib.parse
import threading
import subprocess
from pathlib import Path
import customtkinter as ctk
from PIL import Image, ImageDraw

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

FLEASION_DIR = Path.home() / "Library" / "Application Support" / "FleasionNT"
CONFIGS_DIR = FLEASION_DIR / "configs"

DEST_ROOT = CONFIGS_DIR / "MacOS"
DEST_INTERFACE = DEST_ROOT / "Interface"
DEST_SOURCE = DEST_ROOT / "Source"
DEST_APP_DIR = DEST_ROOT / "app"
SAVED_CONFIGS_DIR = DEST_APP_DIR / "SavedConfigs"
EQUIPPED_STATE_FILE = DEST_APP_DIR / "equipped_state.json"
BLOXSTRIKE_JSON = CONFIGS_DIR / "Bloxstrike.json"

# Paleta UI Estilo CS2 / Valorant
BG_MAIN = "#0b0e14"
BG_PANEL = "#121722"
BG_CARD = "#161c29"
BG_CARD_HOVER = "#1e2638"
BORDER_SUBTLE = "#232c3d"
ACCENT_GOLD = "#f5a623"
ACCENT_BLUE = "#3b82f6"
ACCENT_GREEN = "#10b981"
ACCENT_GREEN_HOVER = "#059669"
TEXT_PRIMARY = "#f8fafc"
TEXT_SECONDARY = "#94a3b8"


def norm_key(text: str) -> str:
    return "".join(ch for ch in urllib.parse.unquote(text).lower() if ch.isalnum())


class BloxStrikeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("BloxStrike Skin & Sound Manager")
        self.geometry("1100x720")
        self.resizable(False, False)
        self.configure(fg_color=BG_MAIN)

        self.selected_skin_card = None
        self.selected_script_path = None
        self.selected_skin_label = ""
        self.photo_cache = {}
        self.icon_cache = {}
        self.readme_map = {}
        self.equipped_state = self.load_equipped_state()
        SAVED_CONFIGS_DIR.mkdir(parents=True, exist_ok=True)

        self._target_progress = 0.0
        self._current_progress = 0.0
        self._animating_progress = False

        self.container = ctk.CTkFrame(self, fg_color=BG_MAIN, corner_radius=0)
        self.container.pack(fill="both", expand=True)

        self.check_fleasion()

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    # ==========================================================================
    # ICONOS DESDE FleasionNT/configs/MacOS/Interface/Icons
    # ==========================================================================
    def _find_icon_path(self, filename: str):
        path = DEST_INTERFACE / "Icons" / filename
        if path.is_file():
            return str(path)
        return None

    def get_icon(self, filename: str, size=(32, 32)):
        cache_key = (filename, size)
        if cache_key in self.icon_cache:
            return self.icon_cache[cache_key]

        path = self._find_icon_path(filename)
        if path:
            try:
                pil_img = Image.open(path).convert("RGBA")
                pil_img.thumbnail(size, Image.Resampling.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                self.icon_cache[cache_key] = ctk_img
                return ctk_img
            except Exception:
                pass
        return None

    def get_bx_logo(self, size=(155, 155)):
        logo = self.get_icon("bx.png", size=size)
        if logo:
            return logo

        cache_key = ("__fallback_bx__", size)
        if cache_key in self.icon_cache:
            return self.icon_cache[cache_key]

        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        pad = 6
        draw.rounded_rectangle([pad, pad, w - pad, h - pad], radius=28, fill=(22, 28, 41, 255), outline=(245, 166, 35, 255), width=4)
        draw.rounded_rectangle([pad + 10, pad + 10, w - pad - 10, h - pad - 10], radius=20, outline=(59, 130, 246, 120), width=2)
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=size)
        self.icon_cache[cache_key] = ctk_img
        return ctk_img

    def parse_readme_images(self):
        # Lee cada bloque de skin entre summaries consecutivos del README.
        mapping = {}
        readme_path = DEST_INTERFACE / "README.md"
        if not readme_path.is_file():
            return mapping
        try:
            content = readme_path.read_text(encoding="utf-8", errors="ignore")
            summaries = list(re.finditer(
                r"<summary[^>]*>(.*?)</summary>", content,
                flags=re.DOTALL | re.IGNORECASE
            ))
            for index, match in enumerate(summaries):
                raw_weapon = re.sub(r"<[^>]+>", "", match.group(1)).strip()
                raw_weapon = re.sub(r"\\s*\\([^)]*\\)\\s*$", "", raw_weapon)
                weapon_key = norm_key(raw_weapon)
                if not weapon_key:
                    continue
                block_end = summaries[index + 1].start() if index + 1 < len(summaries) else len(content)
                block = content[match.end():block_end]
                image_matches = list(re.finditer(r"<img[^>]+src=['\\\"]([^'\\\"]+)['\\\"]", block, flags=re.IGNORECASE))
                for image_index, image_match in enumerate(image_matches):
                    cell_end = image_matches[image_index + 1].start() if image_index + 1 < len(image_matches) else len(block)
                    cell = block[image_match.end():cell_end]
                    skin_match = re.search(r"<sub[^>]*>(.*?)</sub>", cell, flags=re.DOTALL | re.IGNORECASE)
                    if skin_match:
                        skin_name = re.sub(r"<[^>]+>", "", skin_match.group(1)).strip()
                        mapping.setdefault(weapon_key, {})[norm_key(skin_name)] = urllib.parse.unquote(image_match.group(1))
        except Exception as exc:
            print(f"[BloxStrike] No se pudo leer README: {exc}")
        return mapping

    def _resolve_readme_img_path(self, rel_src: str):
        clean_rel = rel_src.lstrip("./").replace("\\", "/")
        basename = os.path.basename(clean_rel)
        candidates = [
            DEST_INTERFACE / "PhotosSkins" / basename,
            DEST_INTERFACE / "PhotosSkins" / Path(clean_rel).name,
            DEST_INTERFACE / clean_rel,
            DEST_ROOT / clean_rel,
        ]
        for path in candidates:
            if path.is_file():
                return str(path)
        return None

    # ==========================================================================
    # 1. VALIDACION DE FLEASIONNT
    # ==========================================================================
    def check_fleasion(self):
        if not CONFIGS_DIR.is_dir():
            self.clear_container()
            card = ctk.CTkFrame(self.container, fg_color=BG_PANEL, corner_radius=20, border_width=1, border_color="#ef4444")
            card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.68, relheight=0.48)

            ctk.CTkLabel(card, text="FLEASION NO DETECTADO", font=("SF Pro Display", 24, "bold"), text_color="#ef4444").pack(pady=(50, 12))
            ctk.CTkLabel(
                card,
                text="No se encontró la carpeta 'configs' en FleasionNT.\nAbre Fleasion al menos una vez para inicializar su entorno\ny luego presiona Reintentar.",
                font=("SF Pro Text", 14),
                text_color=TEXT_SECONDARY,
                justify="center"
            ).pack(pady=10, padx=40)

            ctk.CTkButton(
                card,
                text="Reintentar",
                width=200,
                height=44,
                corner_radius=12,
                font=("SF Pro Text", 15, "bold"),
                fg_color=ACCENT_BLUE,
                hover_color="#2563eb",
                command=self.check_fleasion
            ).pack(pady=28)
        else:
            self.show_splash()

    # ==========================================================================
    # 2. SPLASH SCREEN AESTHETIC + VERIFICACION ESTRICTA DE Bloxstrike.json
    # ==========================================================================
    def show_splash(self):
        self.clear_container()
        self._target_progress = 0.08
        self._current_progress = 0.08

        center_box = ctk.CTkFrame(self.container, fg_color=BG_MAIN, corner_radius=0)
        center_box.place(relx=0.5, rely=0.5, anchor="center")

        logo_img = self.get_bx_logo(size=(155, 155))
        has_real_logo = self._find_icon_path("bx.png") is not None

        if has_real_logo:
            ctk.CTkLabel(center_box, image=logo_img, text="").pack(pady=(0, 22))
        else:
            ctk.CTkLabel(center_box, image=logo_img, text="BX", font=("Arial Black", 46), text_color=ACCENT_GOLD, compound="center").pack(pady=(0, 22))

        ctk.CTkLabel(center_box, text="BLOXSTRIKE", font=("Arial Black", 32), text_color=TEXT_PRIMARY).pack(pady=(0, 4))
        ctk.CTkLabel(center_box, text="CS2 SKINS & SOUNDS INTERFACE", font=("SF Pro Text", 12, "bold"), text_color=ACCENT_GOLD).pack(pady=(0, 34))

        self.progress = ctk.CTkProgressBar(
            center_box,
            width=440,
            height=8,
            corner_radius=4,
            fg_color="#1a2233",
            progress_color=ACCENT_GOLD
        )
        self.progress.set(0.08)
        self.progress.pack(pady=(0, 14))

        self.status_lbl = ctk.CTkLabel(
            center_box,
            text="Verificando Bloxstrike.json en Fleasion...",
            font=("SF Pro Text", 13),
            text_color=TEXT_SECONDARY
        )
        self.status_lbl.pack()

        self._animating_progress = True
        self._animate_progress_loop()

        threading.Thread(target=self.bootstrap_environment, daemon=True).start()

    def _animate_progress_loop(self):
        if not self._animating_progress:
            return
        try:
            diff = self._target_progress - self._current_progress
            if abs(diff) > 0.002:
                self._current_progress += diff * 0.24
                self.progress.set(max(0.0, min(1.0, self._current_progress)))
            self.after(16, self._animate_progress_loop)
        except Exception:
            self._animating_progress = False

    def set_status(self, val: float, text: str):
        self._target_progress = val
        self.after(0, lambda: self.status_lbl.configure(text=text))

    def _smooth_transition_to(self, target_callback):
        self._target_progress = 1.0

        def transition_now():
            self.progress.set(1.0)
            self._animating_progress = False

            overlay = ctk.CTkFrame(self.container, fg_color=BG_MAIN, corner_radius=0)
            overlay.place(relx=0, rely=1.0, relwidth=1.0, relheight=1.0)

            def slide_up(step=0):
                steps = 10
                if step <= steps:
                    t = step / steps
                    ease = 1 - (1 - t) ** 3
                    overlay.place(relx=0, rely=1.0 - ease, relwidth=1.0, relheight=1.0)
                    self.after(16, lambda: slide_up(step + 1))
                else:
                    target_callback()

            slide_up(0)

        self.after(280, transition_now)

    def _has_valid_bloxstrike_json(self) -> bool:
        if not CONFIGS_DIR.is_dir():
            return False
        for item in CONFIGS_DIR.iterdir():
            if item.is_file() and item.name.lower() == "bloxstrike.json" and item.stat().st_size > 100:
                return True
        return False

    def bootstrap_environment(self):
        DEST_INTERFACE.mkdir(parents=True, exist_ok=True)
        DEST_SOURCE.mkdir(parents=True, exist_ok=True)
        DEST_APP_DIR.mkdir(parents=True, exist_ok=True)

        self.set_status(0.35, "Verificando archivos en Fleasion...")
        w_src = DEST_SOURCE / "weapon sounds"
        if w_src.is_dir() and not (CONFIGS_DIR / "weapons").is_dir():
            shutil.copytree(w_src, CONFIGS_DIR / "weapons", dirs_exist_ok=True)

        self.set_status(0.75, "Cargando catálogo visual...")
        self.readme_map = self.parse_readme_images()
        time.sleep(0.25)

        if self._has_valid_bloxstrike_json():
            self.set_status(1.0, "¡Configuración lista!")
            self.after(0, lambda: self._smooth_transition_to(self.show_main_menu))
        else:
            self.set_status(1.0, "Falta Bloxstrike.json — Abriendo instalador...")
            self.after(0, lambda: self._smooth_transition_to(self.show_setup_wizard))

    # ==========================================================================
    # 3. ASISTENTE DE INSTALACION (CUANDO NO EXISTE Bloxstrike.json EN configs/)
    # ==========================================================================
    def _find_source_json(self):
        json_dir = DEST_SOURCE / "Json"
        if json_dir.is_dir():
            jsons = sorted(json_dir.glob("*.json"))
            if jsons:
                return jsons[0]
        jsons = sorted(DEST_SOURCE.glob("*.json"))
        return jsons[0] if jsons else None

    def show_setup_wizard(self):
        self.clear_container()

        header = ctk.CTkFrame(self.container, fg_color="transparent")
        header.pack(pady=(50, 10))

        bx_small = self.get_icon("bx.png", size=(52, 52))
        if bx_small:
            ctk.CTkLabel(header, image=bx_small, text="").pack(pady=(0, 10))

        ctk.CTkLabel(header, text="Configuración Inicial en Fleasion", font=("Arial Black", 26), text_color=TEXT_PRIMARY).pack()
        ctk.CTkLabel(
            header,
            text="No se detectó Bloxstrike.json en FleasionNT/configs.\nCompleta estos 2 pasos para instalar los sonidos y modelos 3D:",
            font=("SF Pro Text", 14),
            text_color=TEXT_SECONDARY,
            justify="center"
        ).pack(pady=(8, 0))

        card = ctk.CTkFrame(self.container, fg_color=BG_PANEL, corner_radius=18, border_width=1, border_color=BORDER_SUBTLE)
        card.pack(padx=160, pady=24, fill="x")

        src_json = self._find_source_json()
        json_name = src_json.name if src_json else "No encontrado en Source/Json"

        self.wiz_status = ctk.CTkLabel(card, text=f"JSON original en Source/Json: {json_name}", font=("SF Pro Text", 14, "bold"), text_color=ACCENT_GOLD)
        self.wiz_status.pack(pady=(30, 20))

        self.btn_step1 = ctk.CTkButton(
            card,
            text="1. Instalar Bloxstrike.json y vincular Sonidos",
            height=52,
            corner_radius=12,
            font=("SF Pro Text", 15, "bold"),
            fg_color=ACCENT_BLUE,
            hover_color="#2563eb",
            command=self.run_step1
        )
        self.btn_step1.pack(pady=10, padx=55, fill="x")

        self.btn_step2 = ctk.CTkButton(
            card,
            text="2. Instalar Modelos 3D (.obj) para Cuchillos y Guantes",
            height=52,
            corner_radius=12,
            font=("SF Pro Text", 15, "bold"),
            state="disabled",
            fg_color=ACCENT_GREEN,
            hover_color=ACCENT_GREEN_HOVER,
            command=self.run_step2
        )
        self.btn_step2.pack(pady=(12, 34), padx=55, fill="x")

    def run_step1(self):
        self.btn_step1.configure(state="disabled", text="Ejecutando Instalar_macOS.py desde Source/Json...")
        threading.Thread(target=self._do_step1, daemon=True).start()

    def _do_step1(self):
        inst_dir = DEST_SOURCE / "Installer bloxstrike_jason"
        inst_py = inst_dir / "Instalar_macOS.py"
        src_json = self._find_source_json()

        if inst_py.is_file():
            aux_json = None
            if src_json and src_json.is_file():
                aux_json = inst_dir / src_json.name
                if not aux_json.exists():
                    shutil.copy2(src_json, aux_json)

            subprocess.run(
                ["python3", str(inst_py)],
                cwd=str(inst_dir),
                input="\n\n\n",
                text=True,
                check=False,
            )

            if aux_json and aux_json.exists():
                aux_json.unlink(missing_ok=True)

        if not self._has_valid_bloxstrike_json() and src_json and src_json.is_file():
            shutil.copy2(src_json, CONFIGS_DIR / "Bloxstrike.json")

        w_src = DEST_SOURCE / "weapon sounds"
        if w_src.is_dir():
            shutil.copytree(w_src, CONFIGS_DIR / "weapons", dirs_exist_ok=True)

        self.after(0, lambda: (
            self.wiz_status.configure(text="✓ Bloxstrike.json y sonidos instalados. Ahora instala los modelos .obj:", text_color="#34d399"),
            self.btn_step1.configure(text="✓ Paso 1 Completado"),
            self.btn_step2.configure(state="normal")
        ))

    def run_step2(self):
        self.btn_step2.configure(state="disabled", text="Instalando modelos 3D (.obj)...")
        threading.Thread(target=self._do_step2, daemon=True).start()

    def _do_step2(self):
        obj_py = DEST_SOURCE / "script" / "obj" / "macOS" / "Instalar_OBJ.py"
        if not obj_py.is_file():
            found = list((DEST_SOURCE / "script").rglob("Instalar_OBJ.py")) if (DEST_SOURCE / "script").is_dir() else []
            if found:
                obj_py = found[0]

        if obj_py.is_file():
            subprocess.run(["python3", str(obj_py)], cwd=str(obj_py.parent), input="\n\n\n", text=True, check=False)

        self.after(0, lambda: (
            self.wiz_status.configure(text="✓ Modelos .obj instalados. Abriendo inventario...", text_color="#34d399"),
            self.after(450, self.show_main_menu)
        ))

    # ==========================================================================
    # 4. MENU PRINCIPAL (SIN BOTON DE ACTUALIZAR DESDE GITHUB)
    # ==========================================================================
    def show_main_menu(self):
        self.clear_container()

        top = ctk.CTkFrame(self.container, fg_color=BG_PANEL, height=68, corner_radius=0)
        top.pack(fill="x")
        top.pack_propagate(False)

        bx_nav = self.get_icon("bx.png", size=(34, 34))
        if bx_nav:
            ctk.CTkLabel(top, image=bx_nav, text="").pack(side="left", padx=(26, 10))

        ctk.CTkLabel(top, text="BLOXSTRIKE INVENTORY", font=("Arial Black", 19), text_color=TEXT_PRIMARY).pack(side="left", padx=(4 if bx_nav else 26, 0))

        hero = ctk.CTkFrame(self.container, fg_color="transparent")
        hero.pack(pady=(42, 28))
        ctk.CTkLabel(hero, text="Selecciona tu Loadout", font=("Arial Black", 26), text_color=TEXT_PRIMARY).pack()
        ctk.CTkLabel(hero, text="Personaliza skins de armas, cuchillos, guantes y cielos en un clic", font=("SF Pro Text", 14), text_color=TEXT_SECONDARY).pack(pady=(6, 0))

        grid = ctk.CTkFrame(self.container, fg_color="transparent")
        grid.pack(expand=True, fill="both", padx=95, pady=(0, 75))
        grid.columnconfigure((0, 1), weight=1)
        grid.rowconfigure(0, weight=3)
        grid.rowconfigure(1, weight=1)

        armas_icon = self.get_icon("armas.png", size=(64, 64))
        skys_icon = self.get_icon("skys.png", size=(64, 64))

        self._create_hero_card(
            parent=grid,
            col=0,
            title="ARMAS & EQUIPAMIENTO",
            subtitle="Rifles • Pistols • SMGs • Heavy • Knives • Gloves",
            accent=ACCENT_GOLD,
            icon_img=armas_icon,
            fallback_glyph="⚔",
            command=self.show_categories
        )

        self._create_hero_card(
            parent=grid,
            col=1,
            title="CUSTOM SKYS",
            subtitle="Cielos personalizados e iluminación atmosférica",
            accent=ACCENT_BLUE,
            icon_img=skys_icon,
            fallback_glyph="✦",
            command=lambda: self.show_skins_gallery(
                "Custom Skyboxes",
                str(self._script_root() / "Skyboxes"),
                "MAIN"
            )
        )

        self._create_config_card(grid)

    def _create_config_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=20, border_width=2, border_color=BORDER_SUBTLE)
        card.grid(row=1, column=0, columnspan=2, padx=22, pady=(12, 0), sticky="nsew")
        label = ctk.CTkLabel(card, text="CONFIGS  ·  Gestor de perfiles / Loadouts", font=("Arial Black", 18), text_color=TEXT_PRIMARY)
        label.place(relx=0.5, rely=0.5, anchor="center")
        for widget in (card, label):
            widget.bind("<Enter>", lambda _e: card.configure(fg_color=BG_CARD_HOVER, border_color=ACCENT_BLUE))
            widget.bind("<Leave>", lambda _e: card.configure(fg_color=BG_CARD, border_color=BORDER_SUBTLE))
            widget.bind("<Button-1>", lambda _e: self.show_configs())

    def _create_hero_card(self, parent, col, title, subtitle, accent, icon_img, fallback_glyph, command):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=20, border_width=2, border_color=BORDER_SUBTLE)
        card.grid(row=0, column=col, padx=22, pady=10, sticky="nsew")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.place(relx=0.5, rely=0.5, anchor="center")

        if icon_img:
            badge = ctk.CTkLabel(inner, image=icon_img, text="")
        else:
            badge = ctk.CTkLabel(inner, text=fallback_glyph, font=("Arial", 44), text_color=accent)
        badge.pack(pady=(0, 18))

        lbl_t = ctk.CTkLabel(inner, text=title, font=("Arial Black", 19), text_color=TEXT_PRIMARY)
        lbl_t.pack(pady=(0, 8))

        lbl_s = ctk.CTkLabel(inner, text=subtitle, font=("SF Pro Text", 13), text_color=TEXT_SECONDARY, wraplength=320, justify="center")
        lbl_s.pack()

        def on_enter(_):
            card.configure(border_color=accent, fg_color=BG_CARD_HOVER)

        def on_leave(_):
            card.configure(border_color=BORDER_SUBTLE, fg_color=BG_CARD)

        for w in (card, inner, badge, lbl_t, lbl_s):
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
            w.bind("<Button-1>", lambda _: command())

    # ==========================================================================
    # 5. CATALOGO JERARQUICO: CATEGORIAS -> ARMAS -> GALERIA DE SKINS
    # ==========================================================================
    def _script_root(self) -> Path:
        return DEST_SOURCE / "script"

    def show_categories(self):
        self.clear_container()
        self._build_navbar("Armas & Equipamiento", self.show_main_menu)

        cats = [
            ("Rifles", "rifles.png", "◈", "AK-47, M4A4, M4A1-S, AWP, AUG..."),
            ("Pistols", "pistols.png", "◈", "Desert Eagle, USP-S, Glock-18, P250..."),
            ("SMGs", "smgs.png", "◈", "MP9, MAC-10, MP5-SD, UMP-45, P90..."),
            ("Heavy", "heavy.png", "◈", "Nova, XM1014, MAG-7, Sawed-Off, Negev..."),
            ("Knives", "knives.png", "◈", "Karambit, Butterfly, M9 Bayonet, Skeleton..."),
            ("Gloves", "gloves.png", "◈", "Operator, Sport, Driver, Hand Wraps (CT / T)"),
        ]

        grid = ctk.CTkFrame(self.container, fg_color="transparent")
        grid.pack(expand=True, fill="both", padx=65, pady=30)
        grid.columnconfigure((0, 1, 2), weight=1)
        grid.rowconfigure((0, 1), weight=1)

        sroot = self._script_root()
        for idx, (cat_name, icon_file, glyph, desc) in enumerate(cats):
            real_cat = "Knifes" if (cat_name == "Knives" and (sroot / "Knifes").is_dir()) else cat_name
            r, c = divmod(idx, 3)

            card = ctk.CTkFrame(grid, fg_color=BG_CARD, corner_radius=16, border_width=1, border_color=BORDER_SUBTLE)
            card.grid(row=r, column=c, padx=14, pady=14, sticky="nsew")

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.place(relx=0.5, rely=0.5, anchor="center")

            c_icon = self.get_icon(icon_file, size=(46, 46))
            if c_icon:
                w_icon = ctk.CTkLabel(inner, image=c_icon, text="")
            else:
                w_icon = ctk.CTkLabel(inner, text=glyph, font=("Arial", 30), text_color=ACCENT_GOLD)
            w_icon.pack(pady=(0, 10))

            w_title = ctk.CTkLabel(inner, text=cat_name.upper(), font=("Arial Black", 16), text_color=TEXT_PRIMARY)
            w_title.pack(pady=(0, 6))

            w_desc = ctk.CTkLabel(inner, text=desc, font=("SF Pro Text", 12), text_color=TEXT_SECONDARY, wraplength=240, justify="center")
            w_desc.pack()

            def make_handlers(crd, rc):
                crd.bind("<Enter>", lambda _: crd.configure(border_color=ACCENT_GOLD, fg_color=BG_CARD_HOVER))
                crd.bind("<Leave>", lambda _: crd.configure(border_color=BORDER_SUBTLE, fg_color=BG_CARD))
                for child in (crd, inner, w_icon, w_title, w_desc):
                    child.bind("<Button-1>", lambda _: self.show_weapons(rc))

            make_handlers(card, real_cat)

    def show_weapons(self, category: str):
        self.clear_container()
        self._build_navbar(f"Categoría: {category}", self.show_categories)

        cat_dir = self._script_root() / category
        weapons_paths = []

        if category == "Gloves":
            for side in ["CT", "T"]:
                s_dir = cat_dir / side
                if s_dir.is_dir():
                    for gtype in sorted(os.listdir(s_dir)):
                        g_path = s_dir / gtype
                        if g_path.is_dir():
                            weapons_paths.append((f"{side} - {gtype}", str(g_path)))
        elif category in ("Knives", "Knifes"):
            allowed = {"karambit", "skeletonknife"}
            if cat_dir.is_dir():
                for w in sorted(os.listdir(cat_dir)):
                    w_path = cat_dir / w
                    if not w_path.is_dir():
                        continue
                    if norm_key(w) in allowed:
                        weapons_paths.append((w, str(w_path)))
                    elif norm_key(w) in ("ct", "t"):
                        for knife in sorted(os.listdir(w_path)):
                            knife_path = w_path / knife
                            if knife_path.is_dir() and norm_key(knife) in allowed:
                                weapons_paths.append((f"{w} - {knife}", str(knife_path)))
        else:
            if cat_dir.is_dir():
                for w in sorted(os.listdir(cat_dir)):
                    w_path = cat_dir / w
                    if w_path.is_dir():
                        weapons_paths.append((w, str(w_path)))

        if category == "Gloves":
            ctk.CTkLabel(
                self.container,
                text="AVISO: Gloves CT tienen IDs pendientes de correccion. Las skins se muestran, pero pueden fallar al equiparse.",
                text_color=ACCENT_GOLD, wraplength=900,
                font=("SF Pro Text", 13, "bold")
            ).pack(pady=(12, 0))
        scroll = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        scroll.pack(expand=True, fill="both", padx=55, pady=22)
        scroll.columnconfigure((0, 1, 2, 3), weight=1)

        for idx, (w_label, w_path) in enumerate(weapons_paths):
            r, c = divmod(idx, 4)
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=16, border_width=1, border_color=BORDER_SUBTLE, width=190, height=190)
            card.grid(row=r, column=c, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)
            active_skin = self._active_skin_from_json(w_label)
            image_path = self._image_from_folders(w_label, active_skin) if active_skin else None
            preview = self._load_photo(image_path, (158, 132)) if image_path else None
            if preview:
                image_label = ctk.CTkLabel(card, image=preview, text="")
            else:
                image_label = ctk.CTkLabel(card, text=("Lo siento, la imagen no esta disponible por el momento" if active_skin else "SIN SKIN ACTIVA"), wraplength=148, width=158, height=132, fg_color=BG_MAIN, text_color=TEXT_SECONDARY)
            image_label.pack(pady=(12, 5))
            name_label = ctk.CTkLabel(card, text=w_label, font=("SF Pro Text", 14, "bold"), text_color=TEXT_PRIMARY)
            name_label.pack(pady=(2, 8))
            for widget in (card, image_label, name_label):
                widget.bind("<Enter>", lambda _e, box=card: box.configure(fg_color=BG_CARD_HOVER, border_color=ACCENT_GOLD))
                widget.bind("<Leave>", lambda _e, box=card: box.configure(fg_color=BG_CARD, border_color=BORDER_SUBTLE))
                widget.bind("<Button-1>", lambda _e, lbl=w_label, p=w_path, cat=category: self.show_skins_gallery(lbl, p, cat))

    def show_skins_gallery(self, weapon_label: str, weapon_dir: str, back_category: str):
        # Galería simétrica: catálogo cuadrado a la izquierda y ficha de selección a la derecha.
        self.clear_container()
        self.selected_skin_card = None
        self.selected_script_path = None
        self.selected_skin_label = ""
        self.gallery_weapon_label = weapon_label
        self.gallery_weapon_dir = weapon_dir

        back_fn = self.show_main_menu if back_category == "MAIN" else lambda: self.show_weapons(back_category)

        nav = ctk.CTkFrame(self.container, fg_color=BG_PANEL, height=64, corner_radius=0)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        ctk.CTkButton(
            nav, text="← Volver", width=105, height=36, corner_radius=10,
            font=("SF Pro Text", 13, "bold"), fg_color="#1e2536",
            hover_color="#2a344a", command=back_fn
        ).pack(side="left", padx=(22, 14))

        ctk.CTkLabel(
            nav, text=f"{weapon_label} — Galería de Skins",
            font=("Arial Black", 17), text_color=TEXT_PRIMARY
        ).pack(side="left")

        search_var = ctk.StringVar()
        search_entry = ctk.CTkEntry(
            nav, textvariable=search_var, placeholder_text="Buscar skin...",
            width=240, height=36, corner_radius=10, fg_color=BG_MAIN,
            border_color=BORDER_SUBTLE, text_color=TEXT_PRIMARY
        )
        search_entry.pack(side="right", padx=24)

        skins = (
            sorted(d for d in os.listdir(weapon_dir)
                   if os.path.isdir(os.path.join(weapon_dir, d)))
            if os.path.isdir(weapon_dir) else []
        )
        photos_dir = str(DEST_INTERFACE / "PhotosSkins")
        all_photos = os.listdir(photos_dir) if os.path.isdir(photos_dir) else []

        # Dos zonas equilibradas: catálogo (2/3) y panel de detalle (1/3).
        content = ctk.CTkFrame(self.container, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=28, pady=22)
        content.grid_columnconfigure(0, weight=2, uniform="gallery")
        content.grid_columnconfigure(1, weight=1, uniform="gallery")
        content.grid_rowconfigure(0, weight=1)

        catalog_panel = ctk.CTkFrame(
            content, fg_color=BG_PANEL, corner_radius=18,
            border_width=1, border_color=BORDER_SUBTLE
        )
        catalog_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        catalog_panel.grid_columnconfigure((0, 1), weight=1, uniform="skin_cards")

        self.gallery_scroll = ctk.CTkScrollableFrame(
            catalog_panel, fg_color="transparent", corner_radius=14
        )
        self.gallery_scroll.pack(fill="both", expand=True, padx=12, pady=12)
        self.gallery_scroll.grid_columnconfigure((0, 1), weight=1, uniform="skin_cards")

        detail_panel = ctk.CTkFrame(
            content, fg_color=BG_PANEL, corner_radius=18,
            border_width=1, border_color=BORDER_SUBTLE, width=310
        )
        detail_panel.grid(row=0, column=1, sticky="nsew", padx=(14, 0))
        detail_panel.grid_propagate(False)

        ctk.CTkLabel(
            detail_panel, text="VISTA PREVIA",
            font=("SF Pro Text", 12, "bold"), text_color=TEXT_SECONDARY
        ).pack(pady=(22, 12))

        self.gallery_detail_image = ctk.CTkLabel(
            detail_panel, text="Selecciona una skin", width=220, height=190,
            fg_color=BG_MAIN, corner_radius=14, text_color=TEXT_SECONDARY
        )
        self.gallery_detail_image.pack(padx=24, pady=(0, 16))

        self.gallery_detail_name = ctk.CTkLabel(
            detail_panel, text="Ninguna skin seleccionada",
            font=("Arial Black", 17), text_color=TEXT_PRIMARY,
            wraplength=250, justify="center"
        )
        self.gallery_detail_name.pack(padx=18, pady=(4, 10))

        self.gallery_detail_status = ctk.CTkLabel(
            detail_panel, text=f"Arma: {weapon_label}\nEstado: sin seleccionar",
            font=("SF Pro Text", 13), text_color=TEXT_SECONDARY,
            justify="center", wraplength=250
        )
        self.gallery_detail_status.pack(padx=18, pady=(0, 18))

        self.btn_equip = ctk.CTkButton(
            detail_panel, text="EQUIPAR SKIN", width=230, height=48,
            corner_radius=12, font=("Arial Black", 14),
            fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER,
            text_color="#ffffff", state="disabled",
            command=self.equip_selected_skin
        )
        self.btn_equip.pack(side="bottom", pady=24, padx=22)

        def render_cards(filter_text=""):
            for child in self.gallery_scroll.winfo_children():
                child.destroy()
            self.selected_skin_card = None

            query = filter_text.strip().lower()
            filtered = [skin for skin in skins if query in skin.lower()] if query else skins

            if not filtered:
                ctk.CTkLabel(
                    self.gallery_scroll, text="No se encontraron skins.",
                    font=("SF Pro Text", 14), text_color=TEXT_SECONDARY
                ).grid(row=0, column=0, columnspan=2, pady=40)
                return

            for idx, skin_name in enumerate(filtered):
                row, col = divmod(idx, 2)
                script_file = os.path.join(weapon_dir, skin_name, f"{skin_name}.py")
                is_selected = self.selected_script_path == script_file

                card = ctk.CTkFrame(
                    self.gallery_scroll,
                    fg_color=BG_CARD_HOVER if is_selected else BG_CARD,
                    corner_radius=16, border_width=2,
                    border_color=ACCENT_GOLD if is_selected else BORDER_SUBTLE,
                    width=190, height=190
                )
                card.grid(row=row, column=col, padx=12, pady=12, sticky="nsew")
                card.grid_propagate(False)

                skin_image = self._find_skin_image(
                    weapon_label, skin_name, photos_dir, all_photos
                )
                if skin_image:
                    image_label = ctk.CTkLabel(card, image=skin_image, text="")
                    image_label.pack(fill="both", expand=True, padx=12, pady=(12, 4))
                else:
                    image_label = ctk.CTkLabel(
                        card, text="Lo siento, la imagen no esta disponible por el momento", width=150, height=125,
                        fg_color=BG_MAIN, corner_radius=12,
                        text_color=TEXT_SECONDARY
                    )
                    image_label.pack(fill="both", expand=True, padx=12, pady=(12, 4))

                name_label = ctk.CTkLabel(
                    card, text=skin_name, font=("SF Pro Text", 13, "bold"),
                    text_color=TEXT_PRIMARY, wraplength=160
                )
                name_label.pack(pady=(3, 10))

                def bind_card(crd, image_widget, name_widget, script_path, label):
                    def choose(_event=None):
                        self.select_skin(crd, script_path, label)
                    def enter(_event=None):
                        if self.selected_skin_card is not crd:
                            crd.configure(fg_color=BG_CARD_HOVER, border_color=ACCENT_BLUE)
                    def leave(_event=None):
                        if self.selected_skin_card is not crd:
                            crd.configure(fg_color=BG_CARD, border_color=BORDER_SUBTLE)
                    for widget in (crd, image_widget, name_widget):
                        widget.bind("<Button-1>", choose)
                        widget.bind("<Enter>", enter)
                        widget.bind("<Leave>", leave)

                bind_card(card, image_label, name_label, script_file, skin_name)

        search_var.trace_add("write", lambda *_: render_cards(search_var.get()))
        render_cards()

    def load_equipped_state(self):
        try:
            data = json.loads(EQUIPPED_STATE_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def save_equipped_state(self):
        EQUIPPED_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        EQUIPPED_STATE_FILE.write_text(json.dumps(self.equipped_state, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_photo(self, path, size=(180, 130)):
        if not path or not Path(path).is_file():
            return None
        key = (str(path), size)
        if key not in self.photo_cache:
            try:
                img = Image.open(path).convert("RGBA")
                img.thumbnail(size, Image.Resampling.LANCZOS)
                self.photo_cache[key] = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            except Exception:
                return None
        return self.photo_cache[key]

    def _active_skin_from_json(self, weapon):
        # Fleasion stores enabled flags at component-rule level.
        # Return a skin only if one unique skin group has enabled rules.
        try:
            data = json.loads(BLOXSTRIKE_JSON.read_text(encoding="utf-8-sig"))
            roots = {x.get("name"): x for x in data.get("replacement_rules", [])}
            candidates = []
            for category in roots.get("Skins", {}).get("children", []):
                for item in category.get("children", []):
                    if norm_key(item.get("name", "")) == norm_key(weapon):
                        candidates.append(item)
            # Gloves have an extra CT/T group.
            if "glove" in weapon.lower():
                for side in roots.get("Gloves", {}).get("children", []):
                    for item in side.get("children", []):
                        if norm_key(item.get("name", "")) in norm_key(weapon):
                            candidates.append(item)
            def enabled(node):
                return bool(node.get("enabled", False)) or any(enabled(c) for c in node.get("children", []))
            def scan(node, ancestors):
                children = node.get("children")
                if children is None:
                    if node.get("enabled"):
                        ignored = {"allskinsbywear", "factorynew", "minimalwear", "fieldtested", "wellworn", "battlescarred"}
                        for name in reversed(ancestors[:-1]):
                            if norm_key(name) not in ignored:
                                found.add(name)
                                break
                else:
                    for child in children:
                        scan(child, ancestors + [child.get("name", "")])
            found = set()
            for item in candidates:
                scan(item, [])
            return next(iter(found)) if len(found) == 1 else None
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _image_from_folders(self, weapon, skin=None):
        root = DEST_INTERFACE / "PhotosSkins"
        if not root.is_dir():
            return None
        # Match the weapon directory exactly; never show a different weapon's skin.
        for category in root.iterdir():
            if not category.is_dir() or category.name == "SinClasificar":
                continue
            weapons = list(category.iterdir())
            if category.name in ("Knives", "Gloves"):
                weapons = [w for side in weapons if side.is_dir() for w in side.iterdir()]
            for w in weapons:
                if not w.is_dir() or norm_key(w.name) != norm_key(weapon):
                    continue
                folders = [p for p in w.iterdir() if p.is_dir()]
                if skin:
                    folders = [p for p in folders if norm_key(p.name) == norm_key(skin)]
                for folder in folders:
                    for img in sorted(folder.iterdir()):
                        if img.is_file() and img.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                            return str(img)
        return None

    def _first_readme_image(self, weapon):
        key = norm_key(weapon)
        for readme_key, skins in self.readme_map.items():
            if key == readme_key or key in readme_key or readme_key in key:
                for rel_path in skins.values():
                    found = self._resolve_readme_img_path(rel_path)
                    if found:
                        return found
        return None

    def _find_skin_image(self, weapon: str, skin: str, photos_dir: str, all_photos: list):
        folder_image = self._image_from_folders(weapon, skin)
        if folder_image:
            return self._load_photo(folder_image, (158, 132))
        key_w = norm_key(weapon)
        key_s = norm_key(skin)
        if len(key_s) < 2:
            return None

        matched_path = None

        if key_w in self.readme_map and key_s in self.readme_map[key_w]:
            matched_path = self._resolve_readme_img_path(self.readme_map[key_w][key_s])

        if not matched_path:
            for r_weapon, skins_dict in self.readme_map.items():
                if (key_w in r_weapon or r_weapon in key_w) and key_s in skins_dict:
                    candidate = self._resolve_readme_img_path(skins_dict[key_s])
                    if candidate:
                        matched_path = candidate
                        break

        if not matched_path:
            for fn in all_photos:
                if not fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                clean = norm_key(os.path.splitext(fn)[0])
                if key_w in clean and key_s in clean:
                    matched_path = os.path.join(photos_dir, fn)
                    break

        if not matched_path:
            for fn in all_photos:
                if not fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                    continue
                clean = norm_key(os.path.splitext(fn)[0])
                if key_s in clean:
                    matched_path = os.path.join(photos_dir, fn)
                    break

        if matched_path and os.path.isfile(matched_path):
            if matched_path not in self.photo_cache:
                try:
                    pil_img = Image.open(matched_path).convert("RGBA")
                    pil_img.thumbnail((240, 140), Image.Resampling.LANCZOS)
                    self.photo_cache[matched_path] = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                except Exception:
                    return None
            return self.photo_cache[matched_path]

        return None

    def select_skin(self, card, script_path: str, skin_name: str):
        if self.selected_skin_card:
            try:
                self.selected_skin_card.configure(
                    border_color=BORDER_SUBTLE, fg_color=BG_CARD
                )
            except Exception:
                pass

        card.configure(border_color=ACCENT_GOLD, fg_color=BG_CARD_HOVER)
        self.selected_skin_card = card
        self.selected_script_path = script_path
        self.selected_skin_label = skin_name

        photos_dir = str(DEST_INTERFACE / "PhotosSkins")
        all_photos = os.listdir(photos_dir) if os.path.isdir(photos_dir) else []
        preview = self._find_skin_image(
            getattr(self, "gallery_weapon_label", ""),
            skin_name, photos_dir, all_photos
        )
        if preview:
            self.gallery_detail_image.configure(image=preview, text="")
        else:
            self.gallery_detail_image.configure(image=None, text="Lo siento, la imagen no esta disponible por el momento")
        self.gallery_detail_name.configure(text=skin_name)
        self.gallery_detail_status.configure(
            text=f"Arma: {getattr(self, 'gallery_weapon_label', '')}\nEstado: lista para equipar",
            text_color=TEXT_SECONDARY
        )
        self.btn_equip.configure(state="normal", text="EQUIPAR SKIN")

    def equip_selected_skin(self):
        if not self.selected_script_path or not os.path.exists(self.selected_script_path):
            self.sel_info_lbl.configure(text="Error: Script .py no encontrado para esta skin.", text_color="#ef4444")
            return

        script_dir = os.path.dirname(self.selected_script_path)
        subprocess.run(["python3", self.selected_script_path], cwd=script_dir, check=False)
        weapon_name = Path(self.selected_script_path).parent.parent.name
        image_path = self._find_skin_image(weapon_name, self.selected_skin_label, str(DEST_INTERFACE / "PhotosSkins"),
                                           os.listdir(DEST_INTERFACE / "PhotosSkins") if (DEST_INTERFACE / "PhotosSkins").is_dir() else [])
        self.equipped_state[weapon_name] = {"skin": self.selected_skin_label, "image": image_path or ""}
        self.save_equipped_state()
        self.sel_info_lbl.configure(
            text=f"✓ ¡{self.selected_skin_label} equipada en Fleasion! Recarga tu config en Roblox.",
            text_color="#34d399"
        )

    def show_configs(self):
        self.clear_container()
        self._build_navbar("CONFIGS · Gestor de Loadouts", self.show_main_menu)
        SAVED_CONFIGS_DIR.mkdir(parents=True, exist_ok=True)
        body = ctk.CTkFrame(self.container, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=70, pady=30)
        ctk.CTkLabel(body, text="Perfiles guardados", font=("Arial Black", 22), text_color=TEXT_PRIMARY).pack(anchor="w", pady=(0, 14))
        self.profile_list = ctk.CTkScrollableFrame(body, fg_color=BG_PANEL, corner_radius=14, height=300)
        self.profile_list.pack(fill="both", expand=True)
        self.profile_name = ctk.CTkEntry(body, placeholder_text="Nombre de la configuración", height=42, fg_color=BG_CARD, border_color=BORDER_SUBTLE)
        self.profile_name.pack(fill="x", pady=(16, 10))
        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(fill="x")
        ctk.CTkButton(actions, text="Crear / Guardar perfil", fg_color=ACCENT_GREEN, hover_color=ACCENT_GREEN_HOVER, command=self.save_profile).pack(side="left", padx=(0, 8))
        ctk.CTkButton(actions, text="Sobrescribir seleccionado", fg_color=ACCENT_BLUE, hover_color="#2563eb", command=self.overwrite_profile).pack(side="left", padx=8)
        ctk.CTkButton(actions, text="Cargar", fg_color="#344256", hover_color="#465873", command=self.load_profile).pack(side="left", padx=8)
        ctk.CTkButton(actions, text="Eliminar", fg_color="#7f2934", hover_color="#9f3442", command=self.delete_profile).pack(side="left", padx=8)
        self.selected_profile = None
        self.refresh_profiles()

    def refresh_profiles(self):
        for child in self.profile_list.winfo_children():
            child.destroy()
        profiles = sorted(SAVED_CONFIGS_DIR.glob("*.json"))
        if not profiles:
            ctk.CTkLabel(self.profile_list, text="Todavía no hay perfiles guardados.", text_color=TEXT_SECONDARY).pack(pady=24)
        for path in profiles:
            btn = ctk.CTkButton(self.profile_list, text=path.stem, anchor="w", fg_color=BG_CARD, hover_color=BG_CARD_HOVER,
                                command=lambda p=path: self._select_profile(p))
            btn.pack(fill="x", padx=10, pady=5)

    def _select_profile(self, path):
        self.selected_profile = path
        self.profile_name.delete(0, "end")
        self.profile_name.insert(0, path.stem)

    def _profile_payload(self):
        if not BLOXSTRIKE_JSON.is_file():
            raise FileNotFoundError(f"No existe {BLOXSTRIKE_JSON}")
        return {"bloxstrike": json.loads(BLOXSTRIKE_JSON.read_text(encoding="utf-8")),
                "equipped_state": self.equipped_state}

    def save_profile(self):
        name = self.profile_name.get().strip()
        if not name:
            self.profile_name.configure(placeholder_text="Escribe un nombre primero")
            return
        safe = re.sub(r"[^A-Za-z0-9 _-]", "", name).strip()
        if not safe:
            return
        try:
            target = SAVED_CONFIGS_DIR / f"{safe}.json"
            target.write_text(json.dumps(self._profile_payload(), ensure_ascii=False, indent=2), encoding="utf-8")
            self.selected_profile = target
            self.refresh_profiles()
        except Exception as exc:
            self._show_error("No se pudo guardar", str(exc))

    def overwrite_profile(self):
        if not self.selected_profile:
            self.save_profile()
            return
        try:
            self.selected_profile.write_text(json.dumps(self._profile_payload(), ensure_ascii=False, indent=2), encoding="utf-8")
            self.refresh_profiles()
        except Exception as exc:
            self._show_error("No se pudo sobrescribir", str(exc))

    def load_profile(self):
        if not self.selected_profile or not self.selected_profile.is_file():
            return
        try:
            payload = json.loads(self.selected_profile.read_text(encoding="utf-8"))
            BLOXSTRIKE_JSON.write_text(json.dumps(payload["bloxstrike"], ensure_ascii=False, indent=2), encoding="utf-8")
            self.equipped_state = payload.get("equipped_state", {})
            self.save_equipped_state()
            self.show_main_menu()
        except Exception as exc:
            self._show_error("No se pudo cargar", str(exc))

    def delete_profile(self):
        if self.selected_profile and self.selected_profile.is_file():
            self.selected_profile.unlink()
            self.selected_profile = None
            self.refresh_profiles()

    def _show_error(self, title, message):
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("520x180")
        ctk.CTkLabel(dialog, text=message, wraplength=470).pack(padx=20, pady=20)
        ctk.CTkButton(dialog, text="Cerrar", command=dialog.destroy).pack(pady=8)

    def _build_navbar(self, title_text: str, back_command):
        nav = ctk.CTkFrame(self.container, fg_color=BG_PANEL, height=64, corner_radius=0)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        ctk.CTkButton(
            nav,
            text="← Volver",
            width=105,
            height=36,
            corner_radius=10,
            font=("SF Pro Text", 13, "bold"),
            fg_color="#1e2536",
            hover_color="#2a344a",
            command=back_command
        ).pack(side="left", padx=(22, 14))

        ctk.CTkLabel(nav, text=title_text, font=("Arial Black", 18), text_color=TEXT_PRIMARY).pack(side="left")


if __name__ == "__main__":
    app = BloxStrikeApp()
    app.mainloop()
"""


def patch_instalar_macos(inst_py_path: Path, json_dir: Path):
    """Asegura que Installer bloxstrike_jason/Instalar_macOS.py lea el JSON desde Source/Json/"""
    if not inst_py_path.is_file() or not json_dir.is_dir():
        return
    try:
        content = inst_py_path.read_text(encoding="utf-8", errors="ignore")
        updated = re.sub(
            r'(os\.path\.dirname\(os\.path\.abspath\(__file__\)\))',
            r'os.path.abspath(os.path.join(\1, "..", "Json"))',
            content,
            count=1,
        )
        if updated != content:
            inst_py_path.write_text(updated, encoding="utf-8")
    except Exception:
        pass


def main():
    print("=== BloxStrike macOS Builder & Installer ===")
    ensure_dependencies()

    previous_root = CONFIGS_DIR / "BloxStrikeInterface"
    if previous_root.is_dir() and not DEST_ROOT.exists():
        previous_root.rename(DEST_ROOT)
        print("[BloxStrike] Carpeta anterior renombrada a MacOS.")
    elif previous_root.is_dir() and DEST_ROOT.exists():
        print("[BloxStrike] Ambas carpetas existen. Se usara MacOS sin borrar la anterior.")

    DEST_INTERFACE.mkdir(parents=True, exist_ok=True)
    DEST_SOURCE.mkdir(parents=True, exist_ok=True)
    DEST_APP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copia la estructura de MacOS dentro de MacOS.
    # El instalador debe permanecer en MacOS/Installer clik here/.
    if not (MACOS_ROOT / "Interface").is_dir() or not (MACOS_ROOT / "Source").is_dir():
        raise FileNotFoundError(
            "No se encontraron MacOS/Interface y MacOS/Source. "
            "Coloca este instalador en MacOS/Installer clik here/."
        )
    src_installer = MACOS_ROOT / "Installer clik here"
    src_interface = MACOS_ROOT / "Interface"
    src_source = MACOS_ROOT / "Source"
    readme_file = REPO_ROOT / "README.md"

    if src_installer.is_dir():
        print(f"[BloxStrike] Clonando Installer clik here -> {DEST_ROOT / src_installer.name}")
        shutil.copytree(src_installer, DEST_ROOT / src_installer.name, dirs_exist_ok=True)
    if src_interface.is_dir():
        print(f"[BloxStrike] Clonando Interface -> {DEST_INTERFACE}")
        shutil.copytree(src_interface, DEST_INTERFACE, dirs_exist_ok=True)

    if src_source.is_dir():
        print(f"[BloxStrike] Clonando Source -> {DEST_SOURCE}")
        shutil.copytree(src_source, DEST_SOURCE, dirs_exist_ok=True)


    if readme_file.is_file():
        shutil.copy2(readme_file, DEST_INTERFACE / "README.md")
    patch_instalar_macos(
        DEST_SOURCE / "Installer bloxstrike_jason" / "Instalar_macOS.py",
        DEST_SOURCE / "Json",
    )

    # Reubicar datos antiguos sin perder perfiles ni configuraciones.
    old_profiles = DEST_ROOT / "SavedConfigs"
    if old_profiles.is_dir():
        shutil.copytree(old_profiles, DEST_APP_DIR / "SavedConfigs", dirs_exist_ok=True)
        shutil.rmtree(old_profiles)
    old_state = DEST_ROOT / "equipped_state.json"
    if old_state.is_file():
        new_state = DEST_APP_DIR / "equipped_state.json"
        if not new_state.exists():
            shutil.move(str(old_state), str(new_state))
        else:
            old_state.unlink()
    # 2. Compilar BloxStrike_Manager.app dentro de FleasionNT/configs/MacOS/app
    build_tmp = Path(tempfile.mkdtemp(prefix="bloxstrike_build_"))
    py_file = build_tmp / "BloxStrike_Manager.py"
    py_file.write_text(APP_SOURCE_CODE, encoding="utf-8")

    print("[BloxStrike] Compilando BloxStrike_Manager.app con PyInstaller...")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--windowed",
            "--collect-all",
            "customtkinter",
            "--name",
            "BloxStrike_Manager",
            str(py_file),
        ],
        cwd=str(build_tmp),
        check=True,
    )

    built_app = build_tmp / "dist" / APP_NAME
    target_app = DEST_APP_DIR / APP_NAME

    if target_app.exists():
        shutil.rmtree(target_app, ignore_errors=True)

    shutil.copytree(built_app, target_app)
    shutil.rmtree(build_tmp, ignore_errors=True)

    shortcut = FLEASION_DIR / "SkinChanger.app"
    if shortcut.is_symlink():
        shortcut.unlink()
    if not shortcut.exists():
        shortcut.symlink_to(target_app, target_is_directory=True)
    print(f"[BloxStrike] Acceso directo: {shortcut}")
    print(f"[BloxStrike] App instalada en: {target_app}")
    subprocess.run(["open", str(target_app)], check=False)


if __name__ == "__main__":
    main()
