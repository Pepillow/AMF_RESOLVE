#!/usr/bin/env python3
"""
AMF Manager  v1.0
=================
Autor: Edu Pepillow  @Edu_Pepillow

Tool to copy AMFs to the corresponding OCF folder before using
"Color → Automatically Link AMF" in Resolve, and delete them afterwards
without touching the original camera files.

Requirements: Python 3.6+ with tkinter
Usage: python3 AMF_Manager.py
"""

import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import shutil
import filecmp
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime

# ============================================================
# TRANSLATIONS
# ============================================================

STRINGS = {
    "en": {
        "title":              "AMF Manager  v1.0",
        "amf_folder":         "AMF folder path",
        "ocf_folder":         "Camera original files folder path",
        "ocf_name_label":     "Folder name where original camera files are located",
        "ocf_name_hint":      "  (all folders containing camera files must share this exact name, e.g. 01_OCF, RAW, Camera)",
        "browse":             "Browse…",
        "copy_btn":           "⬇  Copy AMFs to OCF",
        "delete_btn":         "🗑  Delete AMFs from OCF",
        "clear_log":          "Clear log",
        "log_label":          "Log",
        "confirm_title":      "Confirm deletion",
        "confirm_msg":        "Delete all .amf and .clf files from '{name}' folders inside:\n{path}\n\nCamera files will NOT be touched.",
        "warn_amf":           "Please select the AMF folder.",
        "warn_ocf":           "Please select the OCF folder.",
        "warn_name":          "Please enter the OCF subfolder name.",
        "scanning_amf":       "Scanning AMFs...",
        "amf_found":          "AMFs found: {}",
        "indexing_ocf":       "Indexing OCF in '{}' folders...",
        "clips_indexed":      "Clips indexed in OCF: {}",
        "no_clips":           "⚠ No clips found in '{}' folders inside the OCF.",
        "renaming":           "  → Renaming: {} → {}",
        "already_exists":     "  ↷ Unchanged: {}",
        "updated":            "  ⟳ Updated (newer version): {} → {}/",
        "clf_missing":        "  ⚠ CLF not found next to the AMF: {}  (referenced by {})",
        "copied":             "  ✓ {} → {}/",
        "copy_error":         "  ✗ Error copying {}: {}",
        "no_clip_for":        "  ? No clip found for: {}",
        "copy_summary":       "✓ Copied: {}  ⟳ Updated: {}  ↷ Unchanged: {}  ? No clip: {}  ✗ Errors: {}",
        "copy_next":          "Now go to Resolve: Color → Automatically Link AMF → All Clips",
        "searching_delete":   "Searching .amf and .clf in '{}' folders and subfolders...",
        "deleted":            "  ✓ Deleted: {}",
        "delete_error":       "  ✗ Error deleting {}: {}",
        "delete_summary":     "✓ Deleted: {}  ✗ Errors: {}",
        "copying_title":      "COPYING AMFs TO OCF",
        "deleting_title":     "DELETING AMFs FROM OCF",
        "cancelled":          "Cancelled.",
        "lang_btn":           "Español",
        "prefix_label":       "Prefix match (for AMFs without full clip name)",
        "prefix_enable":      "Enable prefix match",
        "prefix_chars":       "Characters to match:",
        "prefix_amf_example": "AMF name example:",
        "prefix_preview":     "Will match clips starting with:",
    },
    "es": {
        "title":              "AMF Manager  v1.0",
        "amf_folder":         "Ruta carpeta AMF",
        "ocf_folder":         "Ruta carpeta archivos originales de cámara",
        "ocf_name_label":     "Nombre de carpeta donde se encuentran los archivos originales de cámara",
        "ocf_name_hint":      "  (todas las carpetas que contengan archivos de cámara deben tener este mismo nombre, ej: 01_OCF, RAW, Camera)",
        "browse":             "Examinar…",
        "copy_btn":           "⬇  Copiar AMFs al OCF",
        "delete_btn":         "🗑  Borrar AMFs del OCF",
        "clear_log":          "Limpiar log",
        "log_label":          "Log",
        "confirm_title":      "Confirmar borrado",
        "confirm_msg":        "¿Borrar todos los .amf y .clf de las carpetas '{name}' dentro de:\n{path}\n\nLos archivos de cámara NO se tocarán.",
        "warn_amf":           "Selecciona la carpeta de AMFs.",
        "warn_ocf":           "Selecciona la carpeta OCF.",
        "warn_name":          "Introduce el nombre de carpeta OCF.",
        "scanning_amf":       "Escaneando AMFs...",
        "amf_found":          "AMFs encontrados: {}",
        "indexing_ocf":       "Indexando OCF en carpetas '{}'...",
        "clips_indexed":      "Clips indexados en OCF: {}",
        "no_clips":           "⚠ No se encontraron clips en carpetas '{}' dentro del OCF.",
        "renaming":           "  → Renombrando: {} → {}",
        "already_exists":     "  ↷ Sin cambios: {}",
        "updated":            "  ⟳ Actualizado (versión nueva): {} → {}/",
        "clf_missing":        "  ⚠ CLF no encontrado junto al AMF: {}  (referenciado por {})",
        "copied":             "  ✓ {} → {}/",
        "copy_error":         "  ✗ Error copiando {}: {}",
        "no_clip_for":        "  ? Sin clip para: {}",
        "copy_summary":       "✓ Copiados: {}  ⟳ Actualizados: {}  ↷ Sin cambios: {}  ? Sin clip: {}  ✗ Errores: {}",
        "copy_next":          "Ahora ve a Resolve: Color → Automatically Link AMF → All Clips",
        "searching_delete":   "Buscando .amf y .clf en carpetas '{}' y subcarpetas...",
        "deleted":            "  ✓ Borrado: {}",
        "delete_error":       "  ✗ Error borrando {}: {}",
        "delete_summary":     "✓ Borrados: {}  ✗ Errores: {}",
        "copying_title":      "COPIANDO AMFs AL OCF",
        "deleting_title":     "BORRANDO AMFs DEL OCF",
        "cancelled":          "Cancelado.",
        "lang_btn":           "English",
        "prefix_label":       "Match por prefijo (para AMFs sin nombre completo del clip)",
        "prefix_enable":      "Activar match por prefijo",
        "prefix_chars":       "Caracteres a usar:",
        "prefix_amf_example": "Ejemplo nombre AMF:",
        "prefix_preview":     "Reconocerá clips que empiecen por:",
    },
}

# ============================================================
# PREFERENCIAS
# ============================================================

# Monospace font per platform (Menlo only exists on macOS)
if sys.platform == "darwin":
    MONO_FONT = "Menlo"
elif sys.platform.startswith("win"):
    MONO_FONT = "Consolas"
else:
    MONO_FONT = "DejaVu Sans Mono"

PREFS_FILE = Path.home() / ".amf_manager_prefs.json"

def prefs_load():
    try:
        if PREFS_FILE.exists():
            return json.loads(PREFS_FILE.read_text())
    except Exception:
        pass
    return {}

def prefs_save(data):
    try:
        PREFS_FILE.write_text(json.dumps(data, indent=2))
    except Exception:
        pass

# ============================================================
# LÓGICA AMF
# ============================================================

VIDEO_EXTENSIONS = {
    ".mxf", ".mov", ".mp4", ".r3d", ".braw",
    ".ari", ".arx", ".dpx", ".exr", ".tif",
    ".tiff", ".dng", ".mts", ".mkv",
}

def extract_clip_name(amf_path):
    """Extrae el clipName del XML. Fallback: nombre de archivo sin extensión."""
    try:
        tree = ET.parse(amf_path)
        root = tree.getroot()
        for elem in root.iter():
            if elem.tag.endswith("}clipName") or elem.tag == "clipName":
                if elem.text and elem.text.strip():
                    return Path(elem.text.strip()).stem
    except Exception:
        pass
    return Path(amf_path).stem

def extract_clf_names(amf_path):
    """Extrae los nombres de CLF referenciados en <lookTransform>."""
    clfs = []
    try:
        tree = ET.parse(amf_path)
        root = tree.getroot()
        for lt in root.iter():
            if lt.tag.endswith("}lookTransform") or lt.tag == "lookTransform":
                for child in lt:
                    if (child.tag.endswith("}file") or child.tag == "file"):
                        if child.text and child.text.strip().lower().endswith(".clf"):
                            clfs.append(Path(child.text.strip()).name)
    except Exception:
        pass
    return clfs

def resolve_amf_dest_name(amf_path, clip_name):
    """Renombra AMFs de Resolve (Proyecto_Timeline_ClipName_N.amf) a ClipName.amf."""
    original_stem = Path(amf_path).stem
    if original_stem.lower() == clip_name.lower():
        return Path(amf_path).name
    if clip_name.lower() in original_stem.lower():
        return clip_name + ".amf"
    return clip_name + ".amf"

def scan_amf_folder(amf_folder):
    """Escanea carpeta AMF recursivamente. Devuelve [(path, clip_name, [clfs])]."""
    results = []
    for root, dirs, files in os.walk(amf_folder):
        for fname in files:
            if fname.lower().endswith(".amf"):
                amf_path = Path(root) / fname
                clip_name = extract_clip_name(str(amf_path))
                clfs = extract_clf_names(str(amf_path))
                results.append((amf_path, clip_name, clfs))
    return results

def build_ocf_index(ocf_root, target_folder_name, prefix_chars=10):
    """
    Indexa clips dentro de carpetas llamadas target_folder_name y sus subcarpetas.
    Devuelve dos índices:
      - exact:  { clip_stem_lower: carpeta }  para match exacto
      - prefix: { clip_stem_lower[:n]: carpeta } para match por prefijo de N chars
    """
    exact  = {}
    prefix = {}
    for root, dirs, files in os.walk(ocf_root):
        if Path(root).name.lower() == target_folder_name.lower():
            for sub_root, sub_dirs, sub_files in os.walk(root):
                for fname in sub_files:
                    ext = Path(fname).suffix.lower()
                    if ext in VIDEO_EXTENSIONS:
                        stem = Path(fname).stem.lower()
                        exact[stem] = Path(sub_root)
                        if prefix_chars > 0:
                            short = stem[:prefix_chars]
                            if short and short not in prefix:
                                prefix[short] = Path(sub_root)
    return exact, prefix

def copy_amfs_to_ocf(amf_folder, ocf_root, target_folder_name, prefix_chars, log_func, s):
    log_func(s["scanning_amf"])
    amf_list = scan_amf_folder(amf_folder)
    log_func(s["amf_found"].format(len(amf_list)))

    log_func(s["indexing_ocf"].format(target_folder_name))
    exact_index, prefix_index = build_ocf_index(ocf_root, target_folder_name, prefix_chars)
    log_func(s["clips_indexed"].format(len(exact_index)))

    if not exact_index and not prefix_index:
        log_func(s["no_clips"].format(target_folder_name), "WARN")
        return

    copied, updated, skipped, not_found, errors = 0, 0, 0, 0, 0

    for amf_path, clip_name, clfs in amf_list:
        key = clip_name.lower()

        # Match exacto primero
        dest_folder = exact_index.get(key)
        match_type  = "exact"
        # Match por prefijo si no hay exacto
        if not dest_folder and prefix_chars > 0:
            dest_folder = prefix_index.get(key[:prefix_chars])
            match_type  = "prefix"

        if not dest_folder:
            log_func(s["no_clip_for"].format(clip_name), "WARN")
            not_found += 1
            continue

        # Si el match fue por prefijo, usar el nombre completo del clip como destino
        # para que Resolve pueda hacer el link automático por nombre exacto
        if match_type == "prefix":
            # Encontrar el nombre completo del clip en la carpeta destino
            full_clip_name = None
            for fname in os.listdir(str(dest_folder)):
                ext = Path(fname).suffix.lower()
                if ext in VIDEO_EXTENSIONS:
                    stem = Path(fname).stem
                    if stem.lower().startswith(key[:prefix_chars]):
                        full_clip_name = stem
                        break
            dest_base = full_clip_name if full_clip_name else clip_name
        else:
            dest_base = clip_name

        dest_amf_name = resolve_amf_dest_name(amf_path, dest_base)
        dst_amf       = dest_folder / dest_amf_name

        if dest_amf_name != amf_path.name:
            log_func(s["renaming"].format(amf_path.name, dest_amf_name))

        try:
            # Leer el contenido del AMF
            amf_content = amf_path.read_text(encoding="utf-8", errors="replace")

            # Si hay prefix match, actualizar el XML del AMF:
            # 1. clipName → nombre completo del clip
            # 2. file dentro de clipId → nombre completo + extensión original
            # 3. referencias a CLFs específicos del clip → nuevo nombre
            if match_type == "prefix" and full_clip_name:
                import re
                # Encontrar extensión real del archivo de cámara en el OCF
                real_ext = ""
                for fname in os.listdir(str(dest_folder)):
                    if Path(fname).stem.lower() == full_clip_name.lower():
                        real_ext = Path(fname).suffix
                        break

                # 1. Actualizar <aces:clipName>
                amf_content = re.sub(
                    r'(<[^:>]+:clipName[^>]*>)[^<]*(</[^:>]+:clipName>)',
                    rf'\g<1>{full_clip_name}\2',
                    amf_content)

                # 2. Actualizar <aces:file> SOLO dentro de <aces:clipId>
                def replace_clipid(m):
                    block = m.group(0)
                    return re.sub(
                        r'(<[^:>]+:file[^>]*>)[^<]*(</[^:>]+:file>)',
                        rf'\g<1>{full_clip_name}{real_ext}\2',
                        block)
                amf_content = re.sub(
                    r'<[^:>]+:clipId[^>]*>.*?</[^:>]+:clipId>',
                    replace_clipid,
                    amf_content,
                    flags=re.DOTALL)

                # 3. Actualizar referencias a CLFs del clip en lookTransforms
                # Solo los que empiezan por el prefijo corto (no la show LUT)
                clfs_in_xml = re.findall(
                    r'<[^:>]+:file[^>]*>([^<]+)</[^:>]+:file>', amf_content)
                for clf_ref in set(clfs_in_xml):
                    clf_ref_s = clf_ref.strip()
                    stem = Path(clf_ref_s).stem
                    ext  = Path(clf_ref_s).suffix
                    if stem.lower().startswith(key[:prefix_chars]) and ext.lower() == ".clf":
                        clf_new     = full_clip_name + stem[prefix_chars:] + ext
                        amf_content = amf_content.replace(clf_ref_s, clf_new)

            suffix = " [prefix→full name]" if match_type == "prefix" else ""
            if dst_amf.exists():
                old = dst_amf.read_text(encoding="utf-8", errors="replace")
                if old == amf_content:
                    log_func(s["already_exists"].format(dest_amf_name))
                    skipped += 1
                else:
                    dst_amf.write_text(amf_content, encoding="utf-8")
                    log_func(s["updated"].format(dest_amf_name, dest_folder.name) + suffix)
                    updated += 1
            else:
                dst_amf.write_text(amf_content, encoding="utf-8")
                log_func(s["copied"].format(dest_amf_name, dest_folder.name) + suffix)
                copied += 1
        except Exception as e:
            log_func(s["copy_error"].format(dest_amf_name, e), "ERROR")
            errors += 1

        # Copiar CLFs con nombre correcto
        for clf_name in clfs:
            clf_src = amf_path.parent / clf_name
            if not clf_src.exists():
                log_func(s["clf_missing"].format(clf_name, amf_path.name), "WARN")
                continue
            # Solo renombrar el CLF si comparte el mismo prefijo que el AMF
            # (es un CLF específico del clip, no una show LUT compartida)
            clf_stem = Path(clf_name).stem
            if match_type == "prefix" and full_clip_name and clf_stem.lower().startswith(key[:prefix_chars]):
                clf_ext       = Path(clf_name).suffix
                clf_suffix    = clf_stem[prefix_chars:]
                clf_dest_name = full_clip_name + clf_suffix + clf_ext
            else:
                # Show LUT u otro CLF con nombre independiente — copiar tal cual
                clf_dest_name = clf_name

            dst_clf = dest_folder / clf_dest_name
            try:
                if dst_clf.exists():
                    if filecmp.cmp(str(clf_src), str(dst_clf), shallow=False):
                        continue  # idéntico, nada que hacer
                    shutil.copy2(str(clf_src), str(dst_clf))
                    log_func(s["updated"].format(clf_dest_name, dest_folder.name))
                    updated += 1
                else:
                    shutil.copy2(str(clf_src), str(dst_clf))
                    if clf_dest_name != clf_name:
                        log_func(s["renaming"].format(clf_name, clf_dest_name))
                    log_func(s["copied"].format(clf_dest_name, dest_folder.name))
            except Exception as e:
                log_func(s["copy_error"].format(clf_dest_name, e), "ERROR")
                errors += 1

    log_func("─" * 50)
    log_func(s["copy_summary"].format(copied, updated, skipped, not_found, errors))
    log_func(s["copy_next"])

def delete_amfs_from_ocf(ocf_root, target_folder_name, log_func, s):
    log_func(s["searching_delete"].format(target_folder_name))
    deleted, errors = 0, 0

    for root, dirs, files in os.walk(ocf_root):
        if Path(root).name.lower() == target_folder_name.lower():
            for sub_root, sub_dirs, sub_files in os.walk(root):
                for fname in sub_files:
                    ext = Path(fname).suffix.lower()
                    if ext in {".amf", ".clf"}:
                        fpath = Path(sub_root) / fname
                        try:
                            fpath.unlink()
                            log_func(s["deleted"].format(fname))
                            deleted += 1
                        except Exception as e:
                            log_func(s["delete_error"].format(fname, e), "ERROR")
                            errors += 1

    log_func("─" * 50)
    log_func(s["delete_summary"].format(deleted, errors))

# ============================================================
# INTERFAZ GRÁFICA
# ============================================================

class AMFManager(tk.Tk):
    def __init__(self):
        super().__init__()
        self.resizable(True, True)
        self.minsize(620, 540)

        self.prefs   = prefs_load()
        self.lang    = self.prefs.get("lang", "en")
        self._widgets = {}   # referencia a widgets actualizables

        self._build_ui()
        self._load_prefs()
        self._apply_lang()

    # ── Construcción UI ──────────────────────────────────────

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        # Barra superior: título + switch idioma
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(10, 2))
        self._widgets["lang_btn"] = ttk.Button(top, command=self._toggle_lang, width=10)
        self._widgets["lang_btn"].pack(side="right")

        # Carpeta AMF
        frm_amf = ttk.LabelFrame(self)
        frm_amf.pack(fill="x", **pad)
        self._widgets["frm_amf"] = frm_amf
        self.var_amf = tk.StringVar()
        ttk.Entry(frm_amf, textvariable=self.var_amf, width=60).pack(
            side="left", fill="x", expand=True, padx=(8,4), pady=6)
        self._widgets["browse_amf"] = ttk.Button(frm_amf, command=self._browse_amf)
        self._widgets["browse_amf"].pack(side="left", padx=(0,8), pady=6)

        # Carpeta OCF
        frm_ocf = ttk.LabelFrame(self)
        frm_ocf.pack(fill="x", **pad)
        self._widgets["frm_ocf"] = frm_ocf
        self.var_ocf = tk.StringVar()
        ttk.Entry(frm_ocf, textvariable=self.var_ocf, width=60).pack(
            side="left", fill="x", expand=True, padx=(8,4), pady=6)
        self._widgets["browse_ocf"] = ttk.Button(frm_ocf, command=self._browse_ocf)
        self._widgets["browse_ocf"].pack(side="left", padx=(0,8), pady=6)

        # Nombre carpeta OCF
        frm_name = ttk.LabelFrame(self)
        frm_name.pack(fill="x", **pad)
        self._widgets["frm_name"] = frm_name
        inner = ttk.Frame(frm_name)
        inner.pack(fill="x", padx=8, pady=6)
        self.var_folder_name = tk.StringVar(value="01_OCF")
        ttk.Entry(inner, textvariable=self.var_folder_name, width=25).pack(side="left")
        self._widgets["name_hint"] = ttk.Label(inner, foreground="gray")
        self._widgets["name_hint"].pack(side="left")

        # Prefix match
        frm_prefix = ttk.LabelFrame(self)
        frm_prefix.pack(fill="x", **pad)
        self._widgets["frm_prefix"] = frm_prefix

        inner_prefix = ttk.Frame(frm_prefix)
        inner_prefix.pack(fill="x", padx=8, pady=6)

        # Fila 0: checkbox activar
        row0 = ttk.Frame(inner_prefix)
        row0.pack(fill="x", pady=(0,6))
        self.var_prefix_enabled = tk.BooleanVar(value=False)
        self._widgets["prefix_check"] = ttk.Checkbutton(
            row0, variable=self.var_prefix_enabled,
            command=self._toggle_prefix)
        self._widgets["prefix_check"].pack(side="left")
        self._widgets["prefix_check_lbl"] = ttk.Label(row0)
        self._widgets["prefix_check_lbl"].pack(side="left", padx=(4,0))

        # Fila 1: chars + ejemplo AMF
        row1 = ttk.Frame(inner_prefix)
        row1.pack(fill="x", pady=(0,4))
        self._widgets["prefix_chars_lbl"] = ttk.Label(row1)
        self._widgets["prefix_chars_lbl"].pack(side="left")
        self.var_prefix_chars = tk.StringVar(value="10")
        vcmd = (self.register(lambda v: v.isdigit() or v == ""), "%P")
        self._widgets["prefix_spin"] = ttk.Spinbox(
            row1, textvariable=self.var_prefix_chars,
            from_=1, to=60, width=5,
            validate="key", validatecommand=vcmd,
            command=self._update_prefix_preview)
        self._widgets["prefix_spin"].pack(side="left", padx=(6,16))
        self._widgets["prefix_amf_lbl"] = ttk.Label(row1)
        self._widgets["prefix_amf_lbl"].pack(side="left")
        self.var_prefix_amf_example = tk.StringVar(value="")
        self._widgets["prefix_example_entry"] = ttk.Entry(
            row1, textvariable=self.var_prefix_amf_example, width=35)
        self._widgets["prefix_example_entry"].pack(side="left", padx=(4,0))
        self.var_prefix_amf_example.trace_add("write", lambda *_: self._update_prefix_preview())
        self.var_prefix_chars.trace_add("write", lambda *_: self._update_prefix_preview())

        # Fila 2: preview
        row2 = ttk.Frame(inner_prefix)
        row2.pack(fill="x")
        self._widgets["prefix_preview_lbl"] = ttk.Label(row2)
        self._widgets["prefix_preview_lbl"].pack(side="left")
        self._widgets["prefix_preview_val"] = ttk.Label(
            row2, foreground="#2ecc71", font=(MONO_FONT, 11, "bold"))
        self._widgets["prefix_preview_val"].pack(side="left", padx=(4,0))

        # Botones
        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", padx=10, pady=8)
        self._widgets["copy_btn"] = ttk.Button(frm_btn, command=self._copy, width=26)
        self._widgets["copy_btn"].pack(side="left", padx=(0,8))
        self._widgets["delete_btn"] = ttk.Button(frm_btn, command=self._delete, width=26)
        self._widgets["delete_btn"].pack(side="left", padx=(0,8))
        self._widgets["clear_btn"] = ttk.Button(frm_btn, command=self._clear_log)
        self._widgets["clear_btn"].pack(side="right")

        # Log
        frm_log = ttk.LabelFrame(self)
        frm_log.pack(fill="both", expand=True, **pad)
        self._widgets["frm_log"] = frm_log
        self.log_text = tk.Text(
            frm_log, wrap="word", height=14,
            font=(MONO_FONT, 11), bg="#1e1e1e", fg="#d4d4d4",
            insertbackground="white", relief="flat")
        self.log_text.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scroll = ttk.Scrollbar(frm_log, command=self.log_text.yview)
        scroll.pack(side="right", fill="y", pady=4)
        self.log_text["yscrollcommand"] = scroll.set
        self.log_text.tag_config("WARN",  foreground="#f5a623")
        self.log_text.tag_config("ERROR", foreground="#e74c3c")
        self.log_text.tag_config("OK",    foreground="#2ecc71")
        self.log_text.tag_config("DIM",   foreground="#888888")

        # Crédito
        ttk.Label(self, text="@Edu_Pepillow", foreground="gray",
                  font=("Helvetica", 10)).pack(pady=(0, 6))

    def _toggle_prefix(self):
        enabled = self.var_prefix_enabled.get()
        state   = "normal" if enabled else "disabled"
        self._widgets["prefix_spin"].config(state=state)
        self._widgets["prefix_example_entry"].config(state=state)
        self._update_prefix_preview()

    def _update_prefix_preview(self):
        if not self.var_prefix_enabled.get():
            self._widgets["prefix_preview_val"].config(text="—", foreground="gray")
            return
        example = self.var_prefix_amf_example.get()
        try:
            n = int(self.var_prefix_chars.get() or "0")
        except ValueError:
            n = 0
        preview = example[:n] if n > 0 else ""
        self._widgets["prefix_preview_val"].config(
            text=preview if preview else "—",
            foreground="#2ecc71" if preview else "gray")

    def _apply_lang(self):
        s = STRINGS[self.lang]
        self.title(s["title"])
        self._widgets["lang_btn"].config(text=s["lang_btn"])
        self._widgets["frm_amf"].config(text=s["amf_folder"])
        self._widgets["frm_ocf"].config(text=s["ocf_folder"])
        self._widgets["frm_name"].config(text=s["ocf_name_label"])
        self._widgets["name_hint"].config(text=s["ocf_name_hint"])
        self._widgets["frm_prefix"].config(text=s["prefix_label"])
        self._widgets["prefix_check_lbl"].config(text=s["prefix_enable"])
        self._widgets["prefix_chars_lbl"].config(text=s["prefix_chars"])
        self._widgets["prefix_amf_lbl"].config(text=s["prefix_amf_example"])
        self._widgets["prefix_preview_lbl"].config(text=s["prefix_preview"])
        self._widgets["browse_amf"].config(text=s["browse"])
        self._widgets["browse_ocf"].config(text=s["browse"])
        self._widgets["copy_btn"].config(text=s["copy_btn"])
        self._widgets["delete_btn"].config(text=s["delete_btn"])
        self._widgets["clear_btn"].config(text=s["clear_log"])
        self._widgets["frm_log"].config(text=s["log_label"])
        self._update_prefix_preview()

    def _toggle_lang(self):
        self.lang = "es" if self.lang == "en" else "en"
        self.prefs["lang"] = self.lang
        prefs_save(self.prefs)
        self._apply_lang()

    # ── Preferencias ─────────────────────────────────────────

    def _load_prefs(self):
        self.var_amf.set(self.prefs.get("amf_folder", ""))
        self.var_ocf.set(self.prefs.get("ocf_folder", ""))
        self.var_folder_name.set(self.prefs.get("folder_name", "01_OCF"))
        self.var_prefix_enabled.set(self.prefs.get("prefix_enabled", False))
        self.var_prefix_chars.set(self.prefs.get("prefix_chars", "10"))
        self.var_prefix_amf_example.set(self.prefs.get("prefix_example", ""))
        self._toggle_prefix()

    def _save_prefs(self):
        self.prefs["amf_folder"]     = self.var_amf.get()
        self.prefs["ocf_folder"]     = self.var_ocf.get()
        self.prefs["folder_name"]    = self.var_folder_name.get()
        self.prefs["prefix_enabled"] = self.var_prefix_enabled.get()
        self.prefs["prefix_chars"]   = self.var_prefix_chars.get()
        self.prefs["prefix_example"] = self.var_prefix_amf_example.get()
        prefs_save(self.prefs)

    # ── Selectores ───────────────────────────────────────────

    def _browse_amf(self):
        d = filedialog.askdirectory(initialdir=self.var_amf.get() or str(Path.home()))
        if d:
            self.var_amf.set(d)
            # Buscar el primer AMF de la carpeta y usarlo como ejemplo de prefijo
            for root, dirs, files in os.walk(d):
                for fname in files:
                    if fname.lower().endswith(".amf"):
                        stem = Path(fname).stem
                        self.var_prefix_amf_example.set(stem)
                        return

    def _browse_ocf(self):
        d = filedialog.askdirectory(initialdir=self.var_ocf.get() or str(Path.home()))
        if d: self.var_ocf.set(d)

    # ── Log ──────────────────────────────────────────────────

    def _log(self, msg, level="INFO"):
        ts  = datetime.now().strftime("%H:%M:%S")
        tag = ("OK"    if msg.startswith("  ✓") else
               "WARN"  if level == "WARN" or msg.startswith("  ?") else
               "ERROR" if level == "ERROR" else
               "DIM"   if msg.startswith("─") else "INFO")
        self.log_text.insert("end", f"[{ts}] {msg}\n", tag)
        self.log_text.see("end")
        self.update_idletasks()

    def _clear_log(self):
        self.log_text.delete("1.0", "end")

    # ── Validación ───────────────────────────────────────────

    def _validate(self):
        s = STRINGS[self.lang]
        if not self.var_amf.get().strip():
            messagebox.showwarning("", s["warn_amf"]); return False
        if not self.var_ocf.get().strip():
            messagebox.showwarning("", s["warn_ocf"]); return False
        if not self.var_folder_name.get().strip():
            messagebox.showwarning("", s["warn_name"]); return False
        return True

    # ── Acciones ─────────────────────────────────────────────

    def _copy(self):
        if not self._validate(): return
        self._save_prefs()
        s = STRINGS[self.lang]
        try:
            prefix_chars = int(self.var_prefix_chars.get() or "0") if self.var_prefix_enabled.get() else 0
        except ValueError:
            prefix_chars = 0
        self._log("═" * 50, "DIM")
        self._log(s["copying_title"])
        self._log("═" * 50, "DIM")
        copy_amfs_to_ocf(
            self.var_amf.get().strip(),
            self.var_ocf.get().strip(),
            self.var_folder_name.get().strip(),
            prefix_chars,
            self._log, s)

    def _delete(self):
        if not self._validate(): return
        s    = STRINGS[self.lang]
        name = self.var_folder_name.get().strip()
        path = self.var_ocf.get().strip()
        msg  = s["confirm_msg"].format(name=name, path=path)
        if not messagebox.askyesno(s["confirm_title"], msg): return
        self._save_prefs()
        self._log("═" * 50, "DIM")
        self._log(s["deleting_title"])
        self._log("═" * 50, "DIM")
        delete_amfs_from_ocf(path, name, self._log, s)

# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    app = AMFManager()
    app.mainloop()
