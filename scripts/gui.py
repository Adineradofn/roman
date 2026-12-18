#!/usr/bin/env python3
"""Minimal local GUI wrapper for the Roman pipeline (safe defaults)."""

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

try:
    from fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, load_state
except Exception:
    from scripts.fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, load_state

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
LOG_FILE = BASE_DIR / "logs" / "pipeline.log"
APP_LOG_FILE = BASE_DIR / "logs" / "roman_app.log"
FINAL_DIR = VIDEOS_DIR / "final"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline")
    except Exception:
        pass


THEMES = {
    "light": {
        "bg": "#F4F7FB",
        "surface": "#FFFFFF",
        "surface2": "#F8FAFC",
        "text": "#111827",
        "muted": "#667085",
        "border": "#D9E2EF",
        "accent": "#2563EB",
        "accent2": "#7C3AED",
        "accent3": "#059669",
        "btn_fg": "#FFFFFF",
        "muted_btn_bg": "#EEF2F7",
        "muted_btn_fg": "#1F2937",
        "danger_bg": "#FEE2E2",
        "danger_fg": "#991B1B",
        "entry_bg": "#FFFFFF",
        "entry_fg": "#111827",
        "sel_bg": "#DBEAFE",
        "sel_fg": "#111827",
        "status_info_bg": "#EEF4FF",
        "status_info_fg": "#1E40AF",
        "status_ok_bg": "#ECFDF5",
        "status_ok_fg": "#065F46",
        "status_err_bg": "#FEF2F2",
        "status_err_fg": "#991B1B",
        "lamp_glow": "#FDE68A",
        "lamp_bulb": "#FBBF24",
        "lamp_outline": "#D97706",
        "lamp_base": "#94A3B8",
        "lamp_cap": "#64748B",
        "lamp_ray": "#F59E0B",
        "log_bg": "#FCFCFD",
        "log_fg": "#1F2937",
    },
    "dark": {
        "bg": "#0F172A",
        "surface": "#162235",
        "surface2": "#1B2A40",
        "text": "#E6EDF7",
        "muted": "#9AA7BD",
        "border": "#2A3A52",
        "accent": "#3B82F6",
        "accent2": "#8B5CF6",
        "accent3": "#10B981",
        "btn_fg": "#F8FAFC",
        "muted_btn_bg": "#24344C",
        "muted_btn_fg": "#E6EDF7",
        "danger_bg": "#4A232B",
        "danger_fg": "#FECACA",
        "entry_bg": "#0F1B2D",
        "entry_fg": "#E6EDF7",
        "sel_bg": "#2C4A74",
        "sel_fg": "#F8FAFC",
        "status_info_bg": "#1B2D46",
        "status_info_fg": "#BFDBFE",
        "status_ok_bg": "#16382F",
        "status_ok_fg": "#A7F3D0",
        "status_err_bg": "#3A1F28",
        "status_err_fg": "#FECACA",
        "lamp_glow": "#22344D",
        "lamp_bulb": "#4B5563",
        "lamp_outline": "#9CA3AF",
        "lamp_base": "#475569",
        "lamp_cap": "#64748B",
        "lamp_ray": "#334155",
        "log_bg": "#0F1B2D",
        "log_fg": "#D7E3F3",
    },
}


def safe_load_state():
    try:
        state = load_state()
        return state if isinstance(state, dict) else {"processed": {}}
    except Exception as exc:
        return {"processed": {}, "_error": str(exc)}


def clip_counts():
    state = safe_load_state()
    processed = state.get("processed", {})
    if not isinstance(processed, dict):
        processed = {}
    raw = [p for p in RAW_DIR.glob("*.mp4") if p.is_file()] if RAW_DIR.exists() else []
    ready = [p for p in READY_DIR.glob("*.mp4") if p.is_file() and p.stat().st_size > 0] if READY_DIR.exists() else []
    ready_stems = {p.stem.casefold() for p in ready}
    pending = [p for p in raw if p.stem.casefold() not in ready_stems]
    failed = sum(1 for v in processed.values() if isinstance(v, dict) and v.get("status") == "failed")
    uploaded = sum(1 for v in processed.values() if isinstance(v, dict) and (v.get("youtube_video_id") or v.get("uploaded_at")))
    return {"raw": len(raw), "ready": len(ready), "pending": len(pending), "failed": failed, "uploaded": uploaded, "state_error": state.get("_error")}


def read_config():
    if not CONFIG_FILE.exists():
        return {}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_config_merge(patch):
    cfg = read_config()
    cfg.update(patch)
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return cfg


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roman")
        self.geometry("960x700")
        self.minsize(860, 640)
        self._set_window_icon()
        self.after(200, self._set_window_icon)
        cfg = read_config()
        self.theme_name = cfg.get("gui_theme") if cfg.get("gui_theme") in THEMES else "light"
        self.proc = None
        self.log_q = queue.Queue()
        self.busy = False
        self.card_frames = []
        self.muted_labels = []
        self.primary_buttons = {}
        self.secondary_buttons = []
        self.frames = []
        self._build()
        self.apply_theme(self.theme_name)
        self.refresh_status()
        self.after(150, self._drain_log)


    def _set_window_icon(self):
        icon_ico = BASE_DIR / "assets" / "roman.ico"
        icon_png = BASE_DIR / "assets" / "roman icon.png"
        # legacy root locations (backward compat)
        for cand in [BASE_DIR / "roman.ico", BASE_DIR / "roman icon ico.ico"]:
            if not icon_ico.exists() and cand.exists():
                icon_ico = cand
        if not icon_png.exists():
            for cand in [BASE_DIR / "roman icon.png", BASE_DIR / "assets" / "roman.png"]:
                if cand.exists():
                    icon_png = cand
                    break

        if icon_ico.exists():
            ico = str(icon_ico)
            try:
                self.iconbitmap(ico)
            except Exception:
                pass
            try:
                self.iconbitmap(default=ico)
            except Exception:
                pass
            try:
                self.wm_iconbitmap(ico)
            except Exception:
                pass

        if icon_png.exists():
            try:
                self._icon_img = tk.PhotoImage(file=str(icon_png))
                self.iconphoto(False, self._icon_img)
                self.iconphoto(True, self._icon_img)
            except Exception:
                pass

        if os.name == "nt" and icon_ico.exists():
            try:
                import ctypes
                from ctypes import wintypes
                user32 = ctypes.windll.user32
                shell32 = ctypes.windll.shell32
                try:
                    shell32.SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline")
                except Exception:
                    pass

                self.update_idletasks()
                hwnd = wintypes.HWND(self.winfo_id())
                GA_ROOT = 2
                try:
                    user32.GetAncestor.restype = wintypes.HWND
                    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
                    root_hwnd = user32.GetAncestor(hwnd, GA_ROOT)
                    if root_hwnd:
                        hwnd = wintypes.HWND(root_hwnd)
                except Exception:
                    pass

                GCL_HICON = -14
                GCL_HICONSM = -34
                WM_SETICON = 0x0080
                ICON_SMALL = 0
                ICON_BIG = 1
                IMAGE_ICON = 1
                LR_LOADFROMFILE = 0x00000010
                SM_CXICON = 11
                SM_CYICON = 12
                SM_CXSMICON = 49
                SM_CYSMICON = 50

                user32.LoadImageW.restype = wintypes.HANDLE
                user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
                user32.SendMessageW.restype = wintypes.LPARAM
                user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

                cx = user32.GetSystemMetrics(SM_CXICON)
                cy = user32.GetSystemMetrics(SM_CYICON)
                cxsm = user32.GetSystemMetrics(SM_CXSMICON)
                cysm = user32.GetSystemMetrics(SM_CYSMICON)
                ico = str(icon_ico)
                hicon_big = user32.LoadImageW(None, ico, IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
                hicon_small = user32.LoadImageW(None, ico, IMAGE_ICON, cxsm, cysm, LR_LOADFROMFILE)

                def _set_class_icon(index, hicon):
                    for fn_name, res_t, arg_t in (
                        ("SetClassLongPtrW", wintypes.ULONG, wintypes.ULONG),
                        ("SetClassLongW", wintypes.DWORD, wintypes.DWORD),
                    ):
                        try:
                            fn = getattr(ctypes.windll.user32, fn_name)
                            fn.restype = res_t
                            fn.argtypes = [wintypes.HWND, ctypes.c_int, arg_t]
                            fn(hwnd, index, hicon)
                            return
                        except Exception:
                            continue

                for target in (wintypes.HWND(self.winfo_id()), hwnd):
                    if not target:
                        continue
                    if hicon_big:
                        self._hicon_big = hicon_big
                        user32.SendMessageW(target, WM_SETICON, ICON_BIG, hicon_big)
                    if hicon_small:
                        self._hicon_small = hicon_small
                        user32.SendMessageW(target, WM_SETICON, ICON_SMALL, hicon_small)
                if hicon_big:
                    _set_class_icon(GCL_HICON, hicon_big)
                if hicon_small:
                    _set_class_icon(GCL_HICONSM, hicon_small)
            except Exception:
                pass
    def p(self):
        return THEMES[self.theme_name]

    def _card(self, parent, title, subtitle):
        outer = tk.Frame(parent, bd=0, highlightthickness=1)
        header = tk.Frame(outer, name="header")
        header.pack(fill="x", padx=16, pady=(14, 8))
        title_label = tk.Label(header, text=title, font=("Segoe UI", 12, "bold"), name="title")
        title_label.pack(anchor="w")
        sub_label = tk.Label(header, text=subtitle, font=("Segoe UI", 9), name="subtitle", justify="left", wraplength=760)
        sub_label.pack(anchor="w", pady=(2, 0))
        outer._header = header
        outer._title_label = title_label
        outer._subtitle_label = sub_label
        self.card_frames.append(outer)
        self.frames.append(outer)
        self.frames.append(header)
        self.muted_labels.append(sub_label)
        return outer

    def _primary_btn(self, parent, text, command, color_key, transient=False):
        btn = tk.Button(parent, text=text, command=command, font=("Segoe UI", 11, "bold"), relief="flat", bd=0, padx=14, pady=14, cursor="hand2")
        btn._color_key = color_key
        btn._kind = "primary"
        if not transient:
            self.primary_buttons.setdefault(f"_p{len(self.primary_buttons)}", btn)
        return btn

    def _secondary_btn(self, parent, text, command, transient=False):
        btn = tk.Button(parent, text=text, command=command, font=("Segoe UI", 9), relief="flat", bd=0, padx=12, pady=8, cursor="hand2")
        btn._kind = "secondary"
        if not transient:
            self.secondary_buttons.append(btn)
        return btn

    def _build(self):
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self.header = tk.Frame(self, padx=24, pady=18)
        self.header.pack(fill="x")
        left = tk.Frame(self.header, name="left")
        left.pack(side="left", fill="x", expand=True)
        self.frames.extend([self.header, left])
        self.title_label = tk.Label(left, text="Roman Clip Pipeline", font=("Segoe UI", 20, "bold"))
        self.title_label.pack(anchor="w")
        self.subtitle_label = tk.Label(left, text="Ambil clip, proses subtitle, tambah hook, lalu upload dengan aman.", font=("Segoe UI", 10))
        self.subtitle_label.pack(anchor="w", pady=(4, 0))
        self.muted_labels.append(self.subtitle_label)

        right = tk.Frame(self.header, name="right")
        right.pack(side="right", anchor="n")
        self.frames.append(right)
        self.theme_label = tk.Label(right, text="", font=("Segoe UI", 9, "bold"))
        self.theme_label.pack(anchor="e")
        self.lamp = tk.Canvas(right, width=46, height=46, highlightthickness=0, bd=0, cursor="hand2")
        self.lamp.pack(anchor="e", pady=(4, 0))
        self.lamp.bind("<Button-1>", lambda _e: self.toggle_theme())
        self.lamp_hint = tk.Label(right, text="Klik lampu", font=("Segoe UI", 8))
        self.lamp_hint.pack(anchor="e")
        self.muted_labels.extend([self.theme_label, self.lamp_hint])

        self.body = tk.Frame(self, padx=24, pady=0)
        self.body.pack(fill="both", expand=True)
        self.frames.append(self.body)
        self.body.grid_columnconfigure(0, weight=3)
        self.body.grid_columnconfigure(1, weight=2)

        steps = self._card(self.body, "Langkah cepat", "1) Pilih sumber & Run Program  2) Pilih video lalu Hook  3) Upload (default review-only).")
        steps.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        stats = tk.Frame(self.body, name="stats")
        stats.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        stats.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.frames.append(stats)
        self.card_vars = {}
        for i, (key, label) in enumerate([("raw", "Clip mentah"), ("ready", "Siap (ready)"), ("pending", "Perlu diproses"), ("uploaded", "Sudah upload")]):
            card = tk.Frame(stats, padx=14, pady=12, highlightthickness=1)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 10 if i < 3 else 0))
            ml = tk.Label(card, text=label, font=("Segoe UI", 9), name="muted")
            ml.pack(anchor="w")
            var = tk.StringVar(value="0")
            tk.Label(card, textvariable=var, font=("Segoe UI", 20, "bold"), name="value").pack(anchor="w", pady=(4, 0))
            self.card_frames.append(card)
            self.card_vars[key] = var
            for child in card.winfo_children():
                self.frames.append(child)
            self.muted_labels.append(ml)

        action_card = self._card(self.body, "Aksi Utama", "Tiga tombol utama saja. Pengaturan detail ada di Advanced.")
        action_card.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        action_inner = tk.Frame(action_card, name="inner")
        action_inner.pack(fill="x", padx=16, pady=(0, 16))
        action_inner.grid_columnconfigure((0, 1, 2), weight=1)
        self.frames.append(action_inner)
        self.btn_run = self._primary_btn(action_inner, "Run Program\nBuat clip otomatis", self.run_program, "accent")
        self.btn_run.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.btn_hook = self._primary_btn(action_inner, "Hook\nTambah hook ke clip siap", self.run_hook, "accent2")
        self.btn_hook.grid(row=0, column=1, sticky="ew", padx=8)
        self.btn_upload = self._primary_btn(action_inner, "Upload\nReview / upload clip siap", self.run_upload, "accent3")
        self.btn_upload.grid(row=0, column=2, sticky="ew", padx=(8, 0))
        self.primary_buttons = {"run": self.btn_run, "hook": self.btn_hook, "upload": self.btn_upload}

        src_card = self._card(self.body, "Sumber Run Program", "Pilih sumber clip untuk diproses.")
        src_card.grid(row=3, column=0, sticky="nsew", padx=(0, 12), pady=(0, 12))
        src_inner = tk.Frame(src_card, name="inner")
        src_inner.pack(fill="x", padx=16, pady=(0, 16))
        self.frames.append(src_inner)
        self.run_source_var = tk.StringVar(value="Otomatis (fetch + proses)")
        self.run_source_combo = ttk.Combobox(src_inner, textvariable=self.run_source_var, state="readonly",
            values=["Otomatis (fetch + proses)", "Link VOD/Twitch (find moments + proses)", "Folder raw yang sudah ada (proses saja)"], width=42)
        self.run_source_combo.pack(fill="x")
        self.run_source_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_run_source_ui())
        src_row = tk.Frame(src_inner, name="inner2")
        src_row.pack(fill="x", pady=(10, 0))
        self.frames.append(src_row)
        self.vod_url_var = tk.StringVar()
        self.vod_entry = ttk.Entry(src_row, textvariable=self.vod_url_var)
        self.vod_entry.pack(side="left", fill="x", expand=True)
        self.vod_entry.insert(0, "https://www.twitch.tv/videos/...")
        self.raw_target_var = tk.StringVar(value="Semua raw pending")
        self.raw_target_combo = ttk.Combobox(src_row, textvariable=self.raw_target_var, state="readonly")
        self.raw_target_combo.pack(side="left", fill="x", expand=True)
        self.refresh_src_btn = self._secondary_btn(src_row, "Refresh", self.refresh_status)
        self.refresh_src_btn.pack(side="left", padx=(8, 0))
        self.run_hint_var = tk.StringVar(value="")
        self.run_hint_label = tk.Label(src_inner, textvariable=self.run_hint_var, font=("Segoe UI", 9), justify="left", anchor="w", wraplength=420)
        self.run_hint_label.pack(fill="x", pady=(10, 0))
        self.muted_labels.append(self.run_hint_label)

        hook_card = self._card(self.body, "Target Hook / Upload", "Hook memakai video ready yang dipilih di sini.")
        hook_card.grid(row=3, column=1, sticky="nsew", pady=(0, 12))
        hook_inner = tk.Frame(hook_card, name="inner")
        hook_inner.pack(fill="x", padx=16, pady=(0, 16))
        self.frames.append(hook_inner)
        self.hook_target_var = tk.StringVar(value="(belum ada video ready)")
        self.hook_target_combo = ttk.Combobox(hook_inner, textvariable=self.hook_target_var, state="readonly")
        self.hook_target_combo.pack(fill="x")
        hook_row = tk.Frame(hook_inner, name="inner2")
        hook_row.pack(fill="x", pady=(10, 0))
        self.frames.append(hook_row)
        self.refresh_hook_btn = self._secondary_btn(hook_row, "Refresh daftar", self.refresh_hook_targets)
        self.refresh_hook_btn.pack(side="left")
        self.open_final_btn = self._secondary_btn(hook_row, "Buka folder final", lambda: self.open_path(FINAL_DIR))
        self.open_final_btn.pack(side="left", padx=(8, 0))
        self.hook_hint_var = tk.StringVar(value="Tip: pilih clip ready yang ingin diberi hook teks.")
        self.hook_hint_label = tk.Label(hook_inner, textvariable=self.hook_hint_var, font=("Segoe UI", 9), justify="left", anchor="w", wraplength=320)
        self.hook_hint_label.pack(fill="x", pady=(10, 0))
        self.muted_labels.append(self.hook_hint_label)

        status_card = self._card(self.body, "Status", "Ringkasan kondisi pipeline dan aksi terakhir.")
        status_card.grid(row=4, column=0, columnspan=2, sticky="nsew")
        status_inner = tk.Frame(status_card, name="inner")
        status_inner.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.frames.append(status_inner)
        self.status_badge = tk.Label(status_inner, text="Siap", font=("Segoe UI", 10, "bold"), anchor="w", padx=10, pady=8)
        self.status_badge.pack(fill="x")
        self.status_var = tk.StringVar(value="Siap")
        self.message_var = tk.StringVar(value="Siap. Klik Run Program untuk mulai.")
        self.message_label = tk.Label(status_inner, textvariable=self.message_var, font=("Segoe UI", 10), anchor="w", justify="left", wraplength=820)
        self.message_label.pack(fill="x", pady=(10, 0))
        self.muted_labels.append(self.message_label)

        self.footer = tk.Frame(self, padx=24, pady=14)
        self.footer.pack(fill="x", side="bottom")
        self.frames.append(self.footer)
        self.advanced_btn = self._secondary_btn(self.footer, "Advanced", self.open_settings)
        self.advanced_btn.pack(side="left")
        self.open_ready_btn = self._secondary_btn(self.footer, "Buka folder ready", lambda: self.open_path(READY_DIR))
        self.open_ready_btn.pack(side="left", padx=(8, 0))
        self.stop_btn = tk.Button(self.footer, text="Stop", command=self.stop_proc, state="disabled", font=("Segoe UI", 9), relief="flat", padx=12, pady=8, cursor="hand2")
        self.stop_btn.pack(side="left", padx=(8, 0))
        self.footer_hint = tk.Label(self.footer, text="Tip: gunakan lampu di kanan atas untuk ganti tema.", font=("Segoe UI", 9))
        self.footer_hint.pack(side="right")
        self.muted_labels.append(self.footer_hint)


    def apply_theme(self, theme_name):
        self.theme_name = theme_name if theme_name in THEMES else "light"
        p = self.p()

        for frame in self.frames:
            try:
                frame.configure(bg=p["bg"])
            except Exception:
                pass
        for card in self.card_frames:
            card.configure(bg=p["surface"], highlightbackground=p["border"], highlightcolor=p["border"])
            for child in card.winfo_children():
                try:
                    if isinstance(child, tk.Frame):
                        child.configure(bg=p["surface"])
                except Exception:
                    pass

        self.title_label.configure(bg=p["bg"], fg=p["text"])
        self.subtitle_label.configure(bg=p["bg"], fg=p["muted"])
        self.theme_label.configure(bg=p["bg"], fg=p["muted"], text="Mode Terang" if self.theme_name == "light" else "Mode Gelap")
        self.lamp_hint.configure(bg=p["bg"], fg=p["muted"])
        self.footer_hint.configure(bg=p["bg"], fg=p["muted"])

        for label in self.muted_labels:
            try:
                parent_bg = label.master.cget("bg")
            except Exception:
                parent_bg = p["surface"]
            try:
                label.configure(bg=parent_bg, fg=p["muted"])
            except Exception:
                pass
        self.message_label.configure(bg=p["surface"], fg=p["text"])

        for btn in self.primary_buttons.values():
            color = p[btn._color_key]
            btn.configure(bg=color, fg=p["btn_fg"], activebackground=color, activeforeground=p["btn_fg"])
        for btn in self.secondary_buttons:
            btn.configure(bg=p["muted_btn_bg"], fg=p["muted_btn_fg"], activebackground=p["border"], activeforeground=p["muted_btn_fg"])
        self.stop_btn.configure(bg=p["danger_bg"], fg=p["danger_fg"], activebackground=p["danger_bg"], activeforeground=p["danger_fg"])

        self.style.configure("App.TCombobox", fieldbackground=p["entry_bg"], background=p["entry_bg"], foreground=p["entry_fg"], bordercolor=p["border"], lightcolor=p["border"], darkcolor=p["border"], arrowcolor=p["muted"], padding=6)
        self.style.map("App.TCombobox", fieldbackground=[("readonly", p["entry_bg"])], foreground=[("readonly", p["entry_fg"])], selectbackground=[("readonly", p["entry_bg"])], selectforeground=[("readonly", p["entry_fg"])])
        self.style.configure("App.TEntry", fieldbackground=p["entry_bg"], foreground=p["entry_fg"], bordercolor=p["border"], lightcolor=p["border"], darkcolor=p["border"], insertcolor=p["entry_fg"], padding=6)
        self.style.map("App.TEntry", fieldbackground=[("disabled", p["surface2"])], foreground=[("disabled", p["muted"])])
        for combo in [self.run_source_combo, self.raw_target_combo, self.hook_target_combo]:
            combo.configure(style="App.TCombobox")
        self.vod_entry.configure(style="App.TEntry")
        self.option_add("*TCombobox*Listbox.background", p["entry_bg"])
        self.option_add("*TCombobox*Listbox.foreground", p["entry_fg"])
        self.option_add("*TCombobox*Listbox.selectBackground", p["sel_bg"])
        self.option_add("*TCombobox*Listbox.selectForeground", p["sel_fg"])

        self._draw_lamp()
        self.refresh_status_style()

    def _draw_lamp(self):
        p = self.p()
        c = self.lamp
        c.configure(bg=p["bg"])
        c.delete("all")
        if self.theme_name == "light":
            c.create_oval(6, 2, 40, 36, fill=p["lamp_glow"], outline="")
            for x1, y1, x2, y2 in [(23, 0, 23, 4), (5, 11, 9, 11), (37, 11, 41, 11), (8, 4, 11, 7), (35, 4, 38, 7)]:
                c.create_line(x1, y1, x2, y2, fill=p["lamp_ray"], width=2)
            c.create_oval(13, 9, 33, 29, fill=p["lamp_bulb"], outline=p["lamp_outline"], width=2)
            c.create_rectangle(17, 28, 29, 36, fill=p["lamp_base"], outline=p["lamp_cap"], width=1)
            c.create_rectangle(16, 36, 30, 40, fill=p["lamp_cap"], outline=p["lamp_cap"], width=1)
        else:
            c.create_oval(13, 9, 33, 29, fill=p["lamp_bulb"], outline=p["lamp_outline"], width=2)
            c.create_line(18, 15, 28, 25, fill="#374151", width=1)
            c.create_rectangle(17, 28, 29, 36, fill=p["lamp_base"], outline=p["lamp_cap"], width=1)
            c.create_rectangle(16, 36, 30, 40, fill=p["lamp_cap"], outline=p["lamp_cap"], width=1)

    def toggle_theme(self):
        theme = "dark" if self.theme_name == "light" else "light"
        self.apply_theme(theme)
        try:
            write_config_merge({"gui_theme": theme})
        except Exception as exc:
            self.message_var.set(f"Tema ganti tapi gagal disimpan: {exc}")
            return
        self.message_var.set("Mode gelap aktif." if theme == "dark" else "Mode terang aktif.")

    def style_toplevel(self, win):
        p = self.p()
        win.configure(bg=p["bg"])
        def walk(widget):
            for child in widget.winfo_children():
                try:
                    if isinstance(child, (tk.Frame, tk.LabelFrame)):
                        child.configure(bg=p["bg"])
                    elif isinstance(child, tk.Label):
                        child.configure(bg=p["bg"], fg=p["text"])
                    elif isinstance(child, tk.Button):
                        kind = getattr(child, "_kind", "secondary")
                        if kind == "primary":
                            color = p[getattr(child, "_color_key", "accent")]
                            child.configure(bg=color, fg=p["btn_fg"], activebackground=color, activeforeground=p["btn_fg"])
                        else:
                            child.configure(bg=p["muted_btn_bg"], fg=p["muted_btn_fg"], activebackground=p["border"], activeforeground=p["muted_btn_fg"])
                    elif isinstance(child, tk.Text):
                        child.configure(bg=p["log_bg"], fg=p["log_fg"], insertbackground=p["text"])
                except Exception:
                    pass
                walk(child)
        walk(win)

    def refresh_status_style(self):
        p = self.p()
        text = (self.status_var.get() or "").lower()
        if "gagal" in text or "error" in text:
            bg, fg = p["status_err_bg"], p["status_err_fg"]
        elif "selesai" in text or "siap" in text or "berhasil" in text:
            bg, fg = p["status_ok_bg"], p["status_ok_fg"]
        else:
            bg, fg = p["status_info_bg"], p["status_info_fg"]
        self.status_badge.configure(bg=bg, fg=fg)

    def set_status(self, text):
        self.status_var.set(text)
        self.status_badge.configure(text=text)
        self.refresh_status_style()

    def open_path(self, path):
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as exc:
            messagebox.showerror("Buka folder", str(exc))

    def refresh_hook_targets(self):
        clips = []
        if READY_DIR.exists():
            clips = sorted([p for p in READY_DIR.glob("*.mp4") if p.is_file() and p.stat().st_size > 0], key=lambda p: p.stat().st_mtime, reverse=True)
        names = [p.name for p in clips]
        self.hook_target_combo["values"] = names
        current = self.hook_target_var.get()
        if current in names:
            self.hook_target_var.set(current)
        elif names:
            self.hook_target_var.set(names[0])
        else:
            self.hook_target_var.set("(belum ada video ready)")
        return clips

    def _update_run_source_ui(self):
        source = self.run_source_var.get()
        if source == "Link VOD/Twitch (find moments + proses)":
            self.vod_entry.pack(side="left", fill="x", expand=True)
            self.raw_target_combo.pack_forget()
            self.run_hint_var.set("Masukkan link VOD/Twitch. Program akan cari momen menarik lalu proses.")
        elif source == "Folder raw yang sudah ada (proses saja)":
            self.vod_entry.pack_forget()
            self.raw_target_combo.pack(side="left", fill="x", expand=True)
            self._refresh_raw_targets()
            self.run_hint_var.set("Proses clip dari folder videos/raw/. Pilih semua pending atau satu file.")
        else:
            self.vod_entry.pack_forget()
            self.raw_target_combo.pack_forget()
            self.run_hint_var.set("Ambil clip dari sumber otomatis (manual URL/Twitch) lalu proses ke videos/ready/.")

    def _refresh_raw_targets(self):
        raw = []
        if RAW_DIR.exists():
            raw = sorted([p for p in RAW_DIR.glob("*.mp4") if p.is_file()], key=lambda p: p.stat().st_mtime, reverse=True)
        values = ["Semua raw pending"] + [p.name for p in raw]
        self.raw_target_combo["values"] = values
        if self.raw_target_var.get() not in values:
            self.raw_target_var.set(values[0])

    def refresh_status(self):
        counts = clip_counts()
        for key, var in self.card_vars.items():
            var.set(str(counts.get(key, 0)))
        self.refresh_hook_targets()
        self._refresh_raw_targets()
        msg = f"Clip mentah {counts['raw']}, siap {counts['ready']}, perlu diproses {counts['pending']}, sudah upload {counts['uploaded']}."
        if counts.get("state_error"):
            msg += f" State: {counts['state_error']}"
        self.message_var.set(msg)
        self.set_status("Siap")


    def _drain_log(self):
        try:
            while True:
                kind, payload = self.log_q.get_nowait()
                if kind == "line":
                    self._append_log(payload)
                elif kind == "status":
                    self.set_status(payload)
                elif kind == "message":
                    self.message_var.set(payload)
        except queue.Empty:
            pass
        try:
            self.after(150, self._drain_log)
        except Exception:
            pass

    def _append_log(self, text):
        text = (text or "").rstrip("\n")
        if not text:
            return
        app_log = str(text) + "\n"
        try:
            APP_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with APP_LOG_FILE.open("a", encoding="utf-8") as handle:
                handle.write(app_log)
        except Exception:
            pass
        log_win = getattr(self, "_log_win", None)
        if log_win is not None and log_win.winfo_exists():
            widget = getattr(self, "_log_text", None)
            if widget is not None:
                widget.insert("end", text + "\n")
                widget.see("end")

    def start_process(self, cmd, title):
        self.start_processes([cmd], title)

    def start_processes(self, cmds, title):
        if self.busy or (self.proc is not None and self.proc.poll() is None):
            messagebox.showwarning("Proses berjalan", "Proses masih berjalan. Tunggu atau tekan Stop.")
            return
        cmds = [list(c) for c in (cmds or []) if c]
        if not cmds:
            messagebox.showwarning(title, "Tidak ada perintah untuk dijalankan.")
            return
        self.set_status(f"{title} berjalan...")
        self.message_var.set("Menjalankan proses di background (tanpa CMD).")
        self.busy = True
        self._set_buttons_state("disabled")
        env = os.environ.copy()
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        threading.Thread(target=self._run_command_sequence, args=(cmds, title, env), daemon=True).start()

    def _run_command_sequence(self, cmds, title, env):
        total = len(cmds)
        for idx, cmd in enumerate(cmds, start=1):
            if not self.busy:
                break
            label = title if total == 1 else f"{title} ({idx}/{total})"
            self.log_q.put(("status", f"{label} berjalan..."))
            self.log_q.put(("line", f"$ {' '.join(cmd)}"))
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(BASE_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    stdin=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                )
            except Exception as exc:
                self.proc = None
                self.log_q.put(("line", f"[error] {exc}"))
                self.log_q.put(("status", f"{title} gagal"))
                self.log_q.put(("message", f"{title} gagal: {exc}"))
                self.after(0, self._process_done)
                return

            self.proc = proc
            try:
                for line in proc.stdout:
                    self.log_q.put(("line", line))
            except Exception as exc:
                self.log_q.put(("line", f"[reader] {exc}"))
            code = proc.wait()
            self.proc = None
            if code != 0:
                self.log_q.put(("status", f"{title} gagal"))
                self.log_q.put(("message", f"{label} gagal (exit {code}). Cek log di logs/roman_app.log."))
                self.after(0, self._process_done)
                return

        if self.busy:
            self.log_q.put(("status", f"{title} selesai"))
            self.log_q.put(("message", f"{title} selesai."))
        self.after(0, self._process_done)

    def _read_process(self, proc, title):
        try:
            for line in proc.stdout:
                self.log_q.put(("line", line))
        except Exception as exc:
            self.log_q.put(("line", f"[reader] {exc}"))
        code = proc.wait()
        if code == 0:
            self.log_q.put(("status", f"{title} selesai"))
            self.log_q.put(("message", f"{title} selesai dengan exit code 0."))
        else:
            self.log_q.put(("status", f"{title} gagal"))
            self.log_q.put(("message", f"{title} gagal (exit {code}). Cek log di logs/roman_app.log."))
        self.after(0, self._process_done)

    def _process_done(self):
        self.busy = False
        self._set_buttons_state("normal")
        self.refresh_status()
        self._append_log("")

    def _set_buttons_state(self, state):
        for btn in self.primary_buttons.values():
            btn.configure(state=state)
        for btn in self.secondary_buttons:
            btn.configure(state=state)
        self.run_source_combo.configure(state="disabled" if state == "disabled" else "readonly")
        self.raw_target_combo.configure(state="disabled" if state == "disabled" else "readonly")
        self.hook_target_combo.configure(state="disabled" if state == "disabled" else "readonly")
        self.stop_btn.configure(state="normal" if state == "disabled" else "disabled")

    def stop_proc(self):
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return
        if not messagebox.askyesno("Stop", "Hentikan proses yang sedang berjalan?"):
            return
        try:
            proc.terminate()
            self.log_q.put(("status", "Proses dihentikan"))
            self.message_var.set("Proses dihentikan oleh user.")
        except Exception as exc:
            messagebox.showerror("Stop", str(exc))

    def run_program(self):
        if self.busy:
            return
        source = self.run_source_var.get()
        if source == "Link VOD/Twitch (find moments + proses)":
            url = self.vod_url_var.get().strip()
            if not url or url.startswith("https://www.twitch.tv/videos/"):
                messagebox.showwarning("Link VOD", "Masukkan link VOD/Twitch yang valid.")
                return
            cmd = [str(PY), str(SCRIPTS_DIR / "main.py"), "--vod-url", url]
            self.start_process(cmd, "Run Program (VOD)")
        elif source == "Folder raw yang sudah ada (proses saja)":
            target = self.raw_target_var.get()
            clips_to_process = []
            if target != "Semua raw pending" and RAW_DIR.exists():
                path = RAW_DIR / target
                if path.exists():
                    clips_to_process.append(path)
            else:
                pending = [p for p in RAW_DIR.glob("*.mp4") if p.is_file()] if RAW_DIR.exists() else []
                ready = {p.stem.casefold() for p in READY_DIR.glob("*.mp4")} if READY_DIR.exists() else set()
                missing = [p for p in pending if p.stem.casefold() not in ready]
                clips_to_process = missing
            if not clips_to_process:
                messagebox.showinfo("Run Program", "Tidak ada clip yang perlu diproses.")
                return
            cmds = []
            for path in clips_to_process:
                cmds.append([str(PY), str(SCRIPTS_DIR / "process.py"), "--file", str(path)])
            self.start_processes(cmds, "Run Program (Process)")
        elif source == "Otomatis (fetch + proses)":
            # fetch -> process pipeline
            cmds = [
                [str(PY), str(SCRIPTS_DIR / "fetch.py")],
                [str(PY), str(SCRIPTS_DIR / "process.py")],
            ]
            self.start_processes(cmds, "Run Program (Auto)")

    def run_hook(self):
        if self.busy:
            return
        clips = self.refresh_hook_targets()
        if not clips:
            messagebox.showwarning("Hook", "Belum ada video di folder videos/ready/.")
            return
        target = self.hook_target_var.get()
        path = next((p for p in clips if p.name == target), clips[0])
        try:
            hook_text = self._ask_hook_text(path)
        except Exception as exc:
            messagebox.showerror("Hook", f"Gagal membuka dialog hook: {exc}")
            return
        if not hook_text:
            return
        temp_path = Path(tempfile.gettempdir()) / f"roman_hook_input_{os.getpid()}_{int(time.time()*1000)}.txt"
        try:
            temp_path.write_text(hook_text, encoding="utf-8")
            out_path = FINAL_DIR / (path.stem + "_hook.mp4")
            cmd = [str(PY), str(SCRIPTS_DIR / "add_hook.py"), str(path), "--hook-file", str(temp_path), "-o", str(out_path)]
            self.start_process(cmd, "Hook")
            self.after(2000, lambda: self._cleanup_temp(temp_path))
        except Exception as exc:
            messagebox.showerror("Hook", str(exc))

    def _cleanup_temp(self, path):
        self._safe_unlink(path)

    def _safe_unlink(self, path):
        try:
            p = Path(path)
            if str(p) and p.exists():
                p.unlink()
        except Exception:
            pass

    def _ask_hook_text(self, target):
        win = tk.Toplevel(self)
        win.title("Tambah Hook")
        win.geometry("680x340")
        win.minsize(560, 300)
        p = self.p()
        win.configure(bg=p["bg"])
        result = {"text": None}
        temp_path = Path(tempfile.gettempdir()) / f"roman_hook_edit_{os.getpid()}_{int(time.time()*1000)}.txt"
        win._hook_temp = str(temp_path)
        initial = "BRO IS RAGEPROMPTING"

        body = tk.Frame(win, bg=p["bg"])
        body.pack(fill="both", expand=True)

        title = tk.Label(body, text="Tambah Hook", font=("Segoe UI", 14, "bold"), bg=p["bg"], fg=p["text"])
        title.pack(anchor="w", padx=18, pady=(16, 2))
        target_lbl = tk.Label(body, text=f"Video: {target.name}", font=("Segoe UI", 9), bg=p["bg"], fg=p["muted"])
        target_lbl.pack(anchor="w", padx=18)
        prompt = tk.Label(body, text="Teks hook", font=("Segoe UI", 10, "bold"), bg=p["bg"], fg=p["text"])
        prompt.pack(anchor="w", padx=18, pady=(14, 4))
        entry = tk.Entry(body, font=("Segoe UI", 12), bg=p["entry_bg"], fg=p["entry_fg"], insertbackground=p["entry_fg"], relief="solid", bd=1)
        entry.pack(fill="x", padx=18, ipady=7)
        entry.insert(0, initial)
        tip = tk.Label(
            body,
            text="Ketik teks biasa lalu klik 'Pakai Hook'.\nUntuk emoji: klik 'Edit di Notepad (Emoji aman)' -> paste emoji -> Save -> tutup Notepad -> klik 'Pakai Hook'.",
            font=("Segoe UI", 9), justify="left", wraplength=620, bg=p["bg"], fg=p["muted"],
        )
        tip.pack(anchor="w", padx=18, pady=(10, 0))

        btns = tk.Frame(body, bg=p["bg"])
        btns.pack(fill="x", padx=18, pady=18)

        notepad_state = {"used": False, "mtime": None}

        def open_notepad():
            try:
                current = (entry.get() or "").strip() or initial
                temp_path.write_text(current, encoding="utf-8")
                notepad_state["used"] = True
                notepad_state["mtime"] = temp_path.stat().st_mtime_ns
                subprocess.Popen(["notepad.exe", str(temp_path)])
                self.message_var.set("Edit hook di Notepad, lalu Save dan tutup Notepad, lalu klik Pakai Hook.")
            except Exception as exc:
                messagebox.showerror("Hook", f"Gagal buka Notepad: {exc}", parent=win)

        def submit():
            value = (entry.get() or "").strip()
            if notepad_state["used"] and temp_path.exists():
                try:
                    mtime = temp_path.stat().st_mtime_ns
                    file_value = temp_path.read_text(encoding="utf-8-sig").strip()
                    if file_value and (notepad_state["mtime"] is None or mtime >= notepad_state["mtime"]):
                        value = file_value
                except Exception:
                    pass
            if not value:
                messagebox.showwarning("Hook", "Teks hook tidak boleh kosong.", parent=win)
                return
            result["text"] = value
            self._safe_unlink(temp_path)
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()

        def cancel():
            self._safe_unlink(temp_path)
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()

        btn_edit = self._secondary_btn(btns, "Edit di Notepad (Emoji aman)", open_notepad, transient=True)
        btn_edit.pack(side="left")
        btn_ok = self._primary_btn(btns, "Pakai Hook", submit, "accent", transient=True)
        btn_ok.pack(side="left", padx=(8, 0))
        btn_cancel = self._secondary_btn(btns, "Batal", cancel, transient=True)
        btn_cancel.pack(side="left", padx=(8, 0))
        self.style_toplevel(win)
        win.protocol("WM_DELETE_WINDOW", cancel)
        win.bind("<Return>", lambda _e: submit())
        win.bind("<Escape>", lambda _e: cancel())
        win.update_idletasks()
        try:
            win.deiconify()
            win.lift()
            win.focus_force()
            entry.focus_set()
        except Exception:
            pass
        self.wait_window(win)
        return result["text"]

    def run_upload(self):
        if self.busy:
            return
        cfg = read_config()
        review = bool(cfg.get("upload_review_only", True))
        if not messagebox.askyesno("Upload", f"Lanjutkan {'review (tanpa upload)' if review else 'upload'} clip ready?"):
            return
        cmd = [str(PY), str(SCRIPTS_DIR / "upload.py")]
        if review:
            cmd.append("--dry-run")
        self.start_process(cmd, "Upload")

    def open_settings(self):
        win = tk.Toplevel(self)
        win.title("Advanced")
        win.geometry("720x520")
        win.configure(bg=self.p()["bg"])
        win.transient(self)
        win.grab_set()
        cfg = read_config()

        header = tk.Label(win, text="Pengaturan Advanced", font=("Segoe UI", 14, "bold"))
        header.pack(anchor="w", padx=16, pady=(14, 8))
        note = tk.Label(win, text="Perubahan disimpan ke config/config.json. Jangan simpan kunci OAuth di sini.", font=("Segoe UI", 9), justify="left")
        note.pack(anchor="w", padx=16)

        fields = {}
        form = tk.Frame(win)
        form.pack(fill="x", padx=16, pady=12)
        form.grid_columnconfigure(1, weight=1)
        rows = [
            ("upload_review_only", "Upload review-only (disarankan)", "check"),
            ("privacy_status", "Privacy upload (private/unlisted/public)", "text"),
            ("max_downloads", "Maksimal download", "text"),
            ("max_clip_duration", "Durasi clip maksimal (detik)", "text"),
            ("lookback_days", "Lookback hari", "text"),
            ("trim_start_offset", "Trim start offset detik (+ terlambat / - lebih awal)", "text"),
            ("trim_end_offset", "Trim end offset detik (+ lebih panjang / - lebih pendek)", "text"),
            ("trim_start", "Trim start absolut detik (opsional, override)", "text"),
            ("trim_duration", "Trim duration absolut detik (opsional, override)", "text"),
            ("subtitle_margin_v", "Subtitle margin bawah (default 680)", "text"),
        ]
        for row, (key, label, kind) in enumerate(rows):
            lbl = tk.Label(form, text=label, font=("Segoe UI", 9), anchor="w")
            lbl.grid(row=row, column=0, sticky="w", pady=4)
            if kind == "check":
                var = tk.BooleanVar(value=bool(cfg.get(key, True)))
                tk.Checkbutton(form, text="Aktif", variable=var).grid(row=row, column=1, sticky="w")
            else:
                var = tk.StringVar(value=str(cfg.get(key, "")))
                tk.Entry(form, textvariable=var).grid(row=row, column=1, sticky="ew", pady=4)
            fields[key] = var
            self.frames.append(lbl)

        urls_frame = tk.LabelFrame(win, text="Manual URLs (config/manual_urls.txt)")
        urls_frame.pack(fill="both", expand=True, padx=16, pady=(4, 10))
        text = tk.Text(urls_frame, height=10, wrap="none")
        text.pack(fill="both", expand=True, padx=8, pady=8)
        try:
            existing = MANUAL_URLS_FILE.read_text(encoding="utf-8") if MANUAL_URLS_FILE.exists() else ""
        except Exception:
            existing = ""
        text.insert("1.0", existing)
        self._log_text_ref = text
        self._log_win_ref = win

        btns = tk.Frame(win)
        btns.pack(fill="x", padx=16, pady=14)
        def save():
            try:
                patch = {}
                for key, var in fields.items():
                    if key == "upload_review_only":
                        patch[key] = bool(var.get())
                    elif key in ("max_downloads", "max_clip_duration", "lookback_days", "subtitle_margin_v"):
                        raw = var.get().strip()
                        if raw != "":
                            patch[key] = int(raw)
                    elif key in ("trim_start_offset", "trim_end_offset", "trim_start", "trim_duration"):
                        raw = var.get().strip()
                        if raw == "":
                            patch[key] = None
                        else:
                            patch[key] = float(raw)
                    else:
                        patch[key] = var.get().strip()
                write_config_merge(patch)
                MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
                MANUAL_URLS_FILE.write_text(text.get("1.0", "end").strip() + "\n", encoding="utf-8")
                self.message_var.set("Pengaturan Advanced tersimpan.")
                win.destroy()
                self.refresh_status()
            except Exception as exc:
                messagebox.showerror("Advanced", str(exc), parent=win)
        btn_save = self._primary_btn(btns, "Simpan", save, "accent")
        btn_save.pack(side="left")
        btn_cancel = self._secondary_btn(btns, "Batal", win.destroy)
        btn_cancel.pack(side="left", padx=(8, 0))
        self.style_toplevel(win)

    def open_log(self):
        win = tk.Toplevel(self)
        win.title("Log Aplikasi")
        win.geometry("860x520")
        win.configure(bg=self.p()["bg"])
        text = tk.Text(win, wrap="word")
        text.pack(fill="both", expand=True, padx=12, pady=12)
        try:
            content = APP_LOG_FILE.read_text(encoding="utf-8", errors="replace") if APP_LOG_FILE.exists() else "Belum ada log."
        except Exception as exc:
            content = f"Gagal baca log: {exc}"
        text.insert("1.0", content)
        text.see("end")
        self._log_win = win
        self._log_text = text
        self.style_toplevel(win)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
