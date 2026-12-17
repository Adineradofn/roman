#!/usr/bin/env python3
"""Minimal local GUI wrapper for the Roman pipeline (safe defaults)."""

import json
import math
import os
import queue
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

try:
    from fetch import BASE_DIR, READY_DIR, RAW_DIR, STATE_FILE, load_state
except Exception:
    from scripts.fetch import BASE_DIR, READY_DIR, RAW_DIR, STATE_FILE, load_state

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
PYW = BASE_DIR / ".venv" / "Scripts" / "pythonw.exe"
LOG_FILE = BASE_DIR / "logs" / "pipeline.log"
APP_LOG_FILE = BASE_DIR / "logs" / "roman_app.log"
FINAL_DIR = BASE_DIR / "final"

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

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

def latest_ready_for_hook():
    if not READY_DIR.exists():
        return None
    ready = [p for p in READY_DIR.glob("*.mp4") if p.is_file() and p.stat().st_size > 0]
    if not ready:
        return None
    def has_hook(p):
        return (FINAL_DIR / f"{p.stem}_hook.mp4").exists()
    ready.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for p in ready:
        if not has_hook(p):
            return p
    return ready[0]

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roman")
        self.geometry("860x520")
        self.minsize(760, 460)
        self.configure(bg="#f6f7fb")
        self.proc = None
        self.log_q = queue.Queue()
        self.busy = False
        self._build()
        self.refresh_status()
        self.after(150, self._drain_log)

    def _build(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background="#f6f7fb")
        style.configure("Card.TLabel", background="white")
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), background="#f6f7fb")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#555", background="#f6f7fb")
        style.configure("Status.TLabel", font=("Segoe UI", 10, "bold"), background="#f6f7fb")
        style.configure("Big.TButton", font=("Segoe UI", 11, "bold"), padding=10)

        top = tk.Frame(self, bg="#f6f7fb", padx=22, pady=16)
        top.pack(fill="x")
        left = tk.Frame(top, bg="#f6f7fb")
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="Roman", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left, text="Buat clip otomatis dalam 3 langkah mudah.", style="Sub.TLabel").pack(anchor="w", pady=(2, 0))
        self.status_var = tk.StringVar(value="Siap")
        ttk.Label(left, textvariable=self.status_var, style="Status.TLabel").pack(anchor="w", pady=(10, 0))

        gear = tk.Canvas(top, width=36, height=36, bg="#f6f7fb", highlightthickness=0, cursor="hand2")
        gear.pack(side="right", anchor="n")
        self._draw_gear(gear)
        gear.bind("<Button-1>", lambda e: self.open_settings())

        steps = tk.Frame(self, bg="white", padx=18, pady=14, highlightbackground="#e6e8ef", highlightthickness=1)
        steps.pack(fill="x", padx=22, pady=(0, 10))
        tk.Label(steps, text="Cara pakai", font=("Segoe UI", 10, "bold"), bg="white", fg="#222").pack(anchor="w")
        tk.Label(steps, text="1. Pilih sumber Run Program (otomatis / link VOD / raw), lalu klik Run Program.\n2. Pilih video, lalu klik Hook untuk tambah teks hook.\n3. Klik Upload untuk review/upload clip siap (default aman: review saja).",
                 font=("Segoe UI", 10), bg="white", fg="#444", justify="left").pack(anchor="w", pady=(6, 0))

        cards = tk.Frame(self, bg="#f6f7fb", padx=22)
        cards.pack(fill="x", pady=(4, 8))
        self.card_vars = {}
        for key, label in [("raw", "Clip mentah"), ("ready", "Siap (ready)"), ("pending", "Perlu diproses"), ("uploaded", "Sudah upload")]:
            card = tk.Frame(cards, bg="white", padx=14, pady=10, highlightbackground="#e6e8ef", highlightthickness=1)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Label(card, text=label, font=("Segoe UI", 9), bg="white", fg="#666").pack(anchor="w")
            v = tk.StringVar(value="0")
            tk.Label(card, textvariable=v, font=("Segoe UI", 18, "bold"), bg="white", fg="#1f2937").pack(anchor="w")
            self.card_vars[key] = v
        cards.winfo_children()[-1].pack_configure(padx=(0, 0))

        run_box = tk.Frame(self, bg="white", padx=14, pady=10, highlightbackground="#e6e8ef", highlightthickness=1)
        run_box.pack(fill="x", padx=22, pady=(6, 0))
        tk.Label(run_box, text="Sumber Run Program", font=("Segoe UI", 10, "bold"), bg="white", fg="#222").pack(anchor="w")
        src_row = tk.Frame(run_box, bg="white")
        src_row.pack(fill="x", pady=(8, 0))
        self.run_source_var = tk.StringVar(value="Otomatis (fetch + proses)")
        self.run_source_combo = ttk.Combobox(src_row, textvariable=self.run_source_var, state="readonly",
                                             values=["Otomatis (fetch + proses)", "Link VOD/Twitch (find moments + proses)", "Folder raw yang sudah ada (proses saja)"], width=42)
        self.run_source_combo.pack(side="left")
        self.run_source_combo.bind("<<ComboboxSelected>>", lambda e: self._update_run_source_ui())
        self.vod_url_var = tk.StringVar()
        self.vod_entry = ttk.Entry(src_row, textvariable=self.vod_url_var)
        self.vod_entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.vod_entry.insert(0, "https://www.twitch.tv/videos/...")
        self.raw_target_var = tk.StringVar(value="Semua raw pending")
        self.raw_target_combo = ttk.Combobox(src_row, textvariable=self.raw_target_var, state="readonly")
        self.raw_target_combo.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Button(src_row, text="Refresh", command=self.refresh_status, relief="flat", bg="#eef2ff", fg="#3730a3", padx=10, pady=5).pack(side="left", padx=(8, 0))
        self.run_hint_var = tk.StringVar(value="")
        tk.Label(run_box, textvariable=self.run_hint_var, font=("Segoe UI", 9), bg="white", fg="#666").pack(anchor="w", pady=(6, 0))

        actions = tk.Frame(self, bg="#f6f7fb", padx=22, pady=8)
        actions.pack(fill="x", pady=(8, 4))
        self.btn_run = tk.Button(actions, text="Run Program\nBuat clip otomatis", font=("Segoe UI", 12, "bold"), bg="#2563eb", fg="white",
                                 activebackground="#1d4ed8", activeforeground="white", relief="flat", padx=18, pady=16, command=self.run_program)
        self.btn_run.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.btn_hook = tk.Button(actions, text="Hook\nTambah hook ke clip siap", font=("Segoe UI", 12, "bold"), bg="#ffffff", fg="#1f2937",
                                  activebackground="#f3f4f6", relief="flat", padx=18, pady=16, highlightbackground="#d1d5db", highlightthickness=1, command=self.run_hook)
        self.btn_hook.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.btn_upload = tk.Button(actions, text="Upload\nReview / upload clip siap", font=("Segoe UI", 12, "bold"), bg="#ffffff", fg="#1f2937",
                                    activebackground="#f3f4f6", relief="flat", padx=18, pady=16, highlightbackground="#d1d5db", highlightthickness=1, command=self.run_upload)
        self.btn_upload.pack(side="left", fill="x", expand=True)

        hook_box = tk.Frame(self, bg="white", padx=14, pady=10, highlightbackground="#e6e8ef", highlightthickness=1)
        hook_box.pack(fill="x", padx=22, pady=(6, 0))
        tk.Label(hook_box, text="Pilih video untuk Hook (wajib pilih sebelum Hook)", font=("Segoe UI", 10, "bold"), bg="white", fg="#222").pack(anchor="w")
        row = tk.Frame(hook_box, bg="white")
        row.pack(fill="x", pady=(8, 0))
        self.hook_target_var = tk.StringVar(value="(belum ada video ready)")
        self.hook_target_combo = ttk.Combobox(row, textvariable=self.hook_target_var, state="readonly")
        self.hook_target_combo.pack(side="left", fill="x", expand=True)
        tk.Button(row, text="Refresh daftar", command=self.refresh_hook_targets, relief="flat", bg="#eef2ff", fg="#3730a3", padx=10, pady=5).pack(side="left", padx=(8, 0))
        tk.Button(row, text="Buka folder final", command=lambda: self.open_path(FINAL_DIR), relief="flat", bg="#f3f4f6", padx=10, pady=5).pack(side="left", padx=(8, 0))
        self.hook_hint_var = tk.StringVar(value="Tip: pilih clip ready yang ingin diberi hook teks.")
        tk.Label(hook_box, textvariable=self.hook_hint_var, font=("Segoe UI", 9), bg="white", fg="#666").pack(anchor="w", pady=(6, 0))

        ctx = tk.Frame(self, bg="#f6f7fb", padx=22, pady=6)
        ctx.pack(fill="x")
        self.message_var = tk.StringVar(value="Siap. Klik Run Program untuk mulai.")
        tk.Label(ctx, textvariable=self.message_var, font=("Segoe UI", 10), bg="#f6f7fb", fg="#444", anchor="w", justify="left").pack(side="left", fill="x", expand=True)
        self.stop_btn = tk.Button(ctx, text="Stop", command=self.stop_proc, state="disabled", relief="flat", bg="#fee2e2", fg="#991b1b", padx=10, pady=4)
        self.stop_btn.pack(side="right", padx=(8, 0))
        tk.Button(ctx, text="Buka folder ready", command=lambda: self.open_path(READY_DIR), relief="flat", bg="#eef2ff", fg="#3730a3", padx=10, pady=4).pack(side="right")

        foot = tk.Frame(self, bg="#f6f7fb", padx=22, pady=10)
        foot.pack(fill="x", side="bottom")
        tk.Label(foot, text="Tip: tombol utama hanya 3 ini. Pengaturan lain ada di ikon gear (Advanced).", font=("Segoe UI", 9), bg="#f6f7fb", fg="#777").pack(anchor="w")

    def _draw_gear(self, canvas):
        cx, cy, r, inner = 18, 18, 11, 4
        canvas.create_oval(cx-r, cy-r, cx+r, cy+r, outline="#6b7280", width=2)
        canvas.create_oval(cx-inner, cy-inner, cx+inner, cy+inner, outline="#6b7280", width=2)
        for i in range(8):
            a = math.radians(i * 45)
            x1, y1 = cx + (r-2)*math.cos(a), cy + (r-2)*math.sin(a)
            x2, y2 = cx + (r+5)*math.cos(a), cy + (r+5)*math.sin(a)
            canvas.create_line(x1, y1, x2, y2, fill="#6b7280", width=3, capstyle="round")

    def _log_line(self, _text):
        return

    def _drain_log(self):
        try:
            while True:
                item = self.log_q.get_nowait()
                if item is None:
                    self._on_proc_done()
                else:
                    self._handle_proc_line(item)
        except queue.Empty:
            pass
        self.after(150, self._drain_log)

    def _handle_proc_line(self, line):
        low = line.lower()
        if line.startswith("[step]"):
            return
        if "saved " in low and ".mp4" in low:
            self._last_outcome = "processed"
            name = line.strip().split()[-1]
            if "/" in name or "\\" in name:
                name = Path(name.replace("\\", "/")).name
            self._last_saved_name = name
            self.message_var.set(f"Video diproses: {self._last_saved_name}")
            return
        if "no video processed" in low:
            self._last_outcome = "no_video"
            self.message_var.set("Tidak ada video yang diproses.")
            return
        if "no pending clips" in low or "no more candidates" in low:
            self._last_outcome = "no_new"
            self.message_var.set("Tidak ada clip baru untuk diproses.")
            return
        if "need processing (0" in low or "0 need processing" in low:
            self._last_outcome = "no_video"
            self.message_var.set("Selesai - tidak ada video yang diproses.")
            return
        if "skip duplicate" in low:
            self._last_outcome = "skipped_duplicate"
            self.message_var.set(line.strip()[:180])
            return
        if "review only" in low or "dry run" in low:
            self._last_outcome = "review"
            self.message_var.set("Review selesai (tidak upload nyata).")
            return
        if "hook saved" in low or "hook selesai" in low:
            self._last_outcome = "hook_done"
            self.message_var.set(line.strip()[:180])
            return
        if line.startswith("[exit]"):
            return
        if line.startswith("[error]"):
            self._last_outcome = "error"
            self.message_var.set("Gagal: " + line.replace("[error] ", "")[:170])
            return
        if "error" in low and "warning" not in low:
            self.message_var.set(line.strip()[:180])

    def refresh_status(self):
        c = clip_counts()
        for k in ("raw", "ready", "pending", "uploaded"):
            self.card_vars[k].set(str(c.get(k, 0)))
        if c.get("state_error"):
            self.status_var.set("Siap (peringatan baca state)")
            self.message_var.set(f"Peringatan: state.json tidak bisa dibaca penuh ({c['state_error']}).")
        elif not self.busy:
            self.status_var.set("Siap")
        self.refresh_hook_targets()
        self.refresh_run_targets()
        return c

    def refresh_run_targets(self):
        if not hasattr(self, "raw_target_combo"):
            return
        ready_stems = set()
        if READY_DIR.exists():
            ready_stems = {p.stem.casefold() for p in READY_DIR.glob("*.mp4") if p.is_file() and p.stat().st_size > 0}
        raw_files = []
        if RAW_DIR.exists():
            raw_files = sorted([p for p in RAW_DIR.glob("*.mp4") if p.is_file()], key=lambda p: p.stat().st_mtime, reverse=True)
        labels = ["Semua raw pending"]
        self._run_raw_map = {"Semua raw pending": None}
        pending_count = 0
        for p in raw_files:
            pending = p.stem.casefold() not in ready_stems
            if pending:
                pending_count += 1
            label = f"{p.name} ({'pending' if pending else 'sudah ready'})"
            labels.append(label)
            self._run_raw_map[label] = p
        current = self.raw_target_var.get() if hasattr(self, "raw_target_var") else ""
        self.raw_target_combo["values"] = labels
        if current not in labels:
            self.raw_target_var.set(labels[0])
        self._update_run_source_ui(pending_count=pending_count)

    def _update_run_source_ui(self, pending_count=None):
        if not hasattr(self, "run_source_combo"):
            return
        src = self.run_source_var.get()
        show_vod = src.startswith("Link VOD")
        show_raw = src.startswith("Folder raw")
        if show_vod:
            self.vod_entry.pack(side="left", fill="x", expand=True, padx=(10, 0))
        else:
            self.vod_entry.pack_forget()
        if show_raw:
            self.raw_target_combo.pack(side="left", fill="x", expand=True, padx=(10, 0))
        else:
            self.raw_target_combo.pack_forget()
        if show_vod:
            self.run_hint_var.set("Tempel link Twitch VOD, lalu klik Run Program (akan scan moment lalu proses).")
        elif show_raw:
            if pending_count is None:
                pending_count = sum(1 for k, v in getattr(self, "_run_raw_map", {}).items() if v is not None and "(pending)" in k)
            self.run_hint_var.set(f"Pilih video raw spesifik atau proses semua pending. Pending: {pending_count}.")
        else:
            self.run_hint_var.set("Mode otomatis: ambil clip baru lalu proses clip yang belum ready.")

    def refresh_hook_targets(self):
        if not hasattr(self, "hook_target_combo"):
            return
        ready = []
        if READY_DIR.exists():
            ready = sorted([p for p in READY_DIR.glob("*.mp4") if p.is_file() and p.stat().st_size > 0], key=lambda p: p.stat().st_mtime, reverse=True)
        labels = []
        self._hook_map = {}
        for p in ready:
            mark = " (sudah hook)" if (FINAL_DIR / f"{p.stem}_hook.mp4").exists() else ""
            label = f"{p.name}{mark}"
            labels.append(label)
            self._hook_map[label] = p
        if not labels:
            labels = ["(belum ada video ready)"]
            self._hook_map = {}
        current = self.hook_target_var.get()
        self.hook_target_combo["values"] = labels
        if current not in labels:
            pick = labels[0]
            for l in labels:
                if "(sudah hook)" not in l and not l.startswith("("):
                    pick = l
                    break
            self.hook_target_var.set(pick)
        if ready:
            self.hook_hint_var.set(f"{len(ready)} video ready tersedia. Pilih satu lalu klik Hook.")
        else:
            self.hook_hint_var.set("Belum ada video ready. Klik Run Program dulu.")

    def open_path(self, path):
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(path))
        except Exception as exc:
            messagebox.showerror("Gagal membuka folder", str(exc))

    def _set_running(self, running, label=""):
        self.busy = running
        state = "disabled" if running else "normal"
        for b in (self.btn_run, self.btn_hook, self.btn_upload):
            b.config(state=state)
        self.stop_btn.config(state="normal" if running else "disabled")
        if running:
            self.status_var.set(f"Sedang jalan: {label}...")
            self.message_var.set(f"Sedang menjalankan {label}. Mohon tunggu...")
        else:
            self.status_var.set("Siap")

    def _run_commands(self, commands, label, done_message=None, cleanup_files=None):
        if self.proc is not None:
            messagebox.showinfo("Sedang berjalan", "Tunggu proses sebelumnya selesai, atau klik Stop.")
            return
        if not PY.exists():
            messagebox.showerror("Python belum siap", f"Venv tidak ditemukan:\n{PY}\n\nJalankan setup.bat dulu (sekali saja).")
            return
        self._set_running(True, label)
        self._last_outcome = None
        self._last_saved_name = None
        self._stop_requested = False
        self._cleanup_files = list(cleanup_files or [])

        def worker():
            final_code = 0
            try:
                env = os.environ.copy()
                env.setdefault("PYTHONUTF8", "1")
                env.setdefault("PYTHONIOENCODING", "utf-8")
                env.setdefault("PYTHONUNBUFFERED", "1")
                env.setdefault("HF_HOME", r"D:\data\whisper")
                env.setdefault("HUGGINGFACE_HUB_CACHE", r"D:\data\whisper\hub")
                for cmd in commands:
                    self.log_q.put(f"[step] {' '.join(str(x) for x in cmd)}")
                    proc = subprocess.Popen(
                        cmd,
                        cwd=str(BASE_DIR),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        bufsize=1,
                        env=env,
                        creationflags=CREATE_NO_WINDOW,
                    )
                    self.proc = proc
                    assert proc.stdout is not None
                    for line in proc.stdout:
                        self.log_q.put(line.rstrip("\n"))
                    final_code = proc.wait()
                    self.proc = None
                    if self._stop_requested:
                        break
                    if final_code != 0:
                        break
                if self._stop_requested:
                    self.log_q.put("[error] Dihentikan oleh user.")
                elif final_code == 0:
                    if done_message:
                        self.log_q.put(f"[exit] {done_message}")
                    elif self._last_outcome == "processed":
                        name = f": {self._last_saved_name}" if self._last_saved_name else ""
                        self.log_q.put(f"[exit] Selesai - 1 video diproses{name}.")
                    elif self._last_outcome == "no_new":
                        self.log_q.put("[exit] Selesai - tidak ada clip baru untuk diproses.")
                    elif self._last_outcome == "no_video":
                        self.log_q.put("[exit] Selesai - tidak ada video yang diproses.")
                    elif self._last_outcome == "review":
                        self.log_q.put("[exit] Review selesai (tidak upload nyata).")
                    elif self._last_outcome == "skipped_duplicate":
                        self.log_q.put("[exit] Selesai - dilewati (sudah pernah diupload/duplikat).")
                    elif self._last_outcome == "hook_done":
                        self.log_q.put("[exit] Hook selesai.")
                    else:
                        self.log_q.put(f"[exit] {label} selesai.")
                else:
                    self.log_q.put(f"[error] {label} gagal (kode {final_code}). Cek Advanced > Lihat log jika perlu.")
            except Exception as exc:
                self.proc = None
                self.log_q.put(f"[error] {exc}")
            finally:
                self.proc = None
                for f in getattr(self, "_cleanup_files", []):
                    try:
                        p = Path(f)
                        if p.exists():
                            p.unlink()
                    except Exception:
                        pass
                self._cleanup_files = []
                self.log_q.put(None)

        threading.Thread(target=worker, daemon=True).start()

    def _on_proc_done(self):
        self._set_running(False)
        c = self.refresh_status()
        if self.message_var.get().startswith("Sedang"):
            if c["pending"] == 0:
                self.message_var.set("Selesai - tidak ada video yang diproses.")
            else:
                self.message_var.set("Selesai.")

    def stop_proc(self):
        proc = self.proc
        if proc is None:
            return
        if messagebox.askyesno("Stop", "Hentikan proses yang sedang berjalan?"):
            try:
                self._stop_requested = True
                proc.terminate()
                self.message_var.set("Dihentikan oleh user.")
            except Exception as exc:
                messagebox.showerror("Stop gagal", str(exc))

    def run_program(self):
        src = self.run_source_var.get() if hasattr(self, "run_source_var") else "Otomatis (fetch + proses)"
        if src.startswith("Link VOD"):
            url = (self.vod_url_var.get() or "").strip()
            if not url or url.lower().startswith("http") is False:
                messagebox.showwarning("VOD URL", "Masukkan link VOD/Twitch yang valid (http/https).")
                return
            self._run_commands(
                [
                    [str(PY), str(SCRIPTS_DIR / "find_moments.py"), url, "--cut"],
                    [str(PY), str(SCRIPTS_DIR / "process.py")],
                ],
                "Run Program (VOD)",
            )
            return
        if src.startswith("Folder raw"):
            selected = self.raw_target_var.get() if hasattr(self, "raw_target_var") else "Semua raw pending"
            target = self._run_raw_map.get(selected) if hasattr(self, "_run_raw_map") else None
            if target is None:
                self._run_commands([[str(PY), str(SCRIPTS_DIR / "process.py")]], "Run Program (Raw)")
            else:
                self._run_commands([[str(PY), str(SCRIPTS_DIR / "process.py"), "--file", str(target)]], "Run Program (Raw)")
            return
        self._run_commands(
            [
                [str(PY), str(SCRIPTS_DIR / "fetch.py")],
                [str(PY), str(SCRIPTS_DIR / "process.py")],
            ],
            "Run Program",
        )

    def _ask_hook_text(self, target):
        win = tk.Toplevel(self)
        win.title("Tambah Hook")
        win.geometry("640x260")
        win.configure(bg="#f6f7fb")
        win.transient(self)
        win.grab_set()
        result = {"text": None}
        temp_path = Path(tempfile.gettempdir()) / f"roman_hook_input_{os.getpid()}.txt"
        initial = "BRO IS RAGEPROMPTING😭🥀"

        tk.Label(win, text="Tambah Hook", font=("Segoe UI", 13, "bold"), bg="#f6f7fb", fg="#111").pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(win, text=f"Video: {target.name}", font=("Segoe UI", 9), bg="#f6f7fb", fg="#555").pack(anchor="w", padx=16)
        tk.Label(win, text="Teks hook (emoji aman lewat Notepad):", font=("Segoe UI", 9), bg="#f6f7fb", fg="#333").pack(anchor="w", padx=16, pady=(12, 4))
        entry = tk.Entry(win, font=("Segoe UI Emoji", 12))
        entry.pack(fill="x", padx=16)
        entry.insert(0, initial)
        entry.focus_set()
        entry.selection_range(0, "end")
        tk.Label(win, text="Tip: untuk emoji, klik 'Edit di Notepad' lalu simpan & tutup Notepad.", font=("Segoe UI", 9), bg="#f6f7fb", fg="#666").pack(anchor="w", padx=16, pady=(8, 0))

        btns = tk.Frame(win, bg="#f6f7fb")
        btns.pack(fill="x", padx=16, pady=16)

        def open_notepad():
            try:
                current = entry.get().strip() or initial
                temp_path.write_text(current, encoding="utf-8")
                subprocess.Popen(["notepad.exe", str(temp_path)])
                self.message_var.set("Edit hook di Notepad, lalu Save dan tutup Notepad, lalu klik Pakai Hook.")
            except Exception as exc:
                messagebox.showerror("Hook", f"Gagal buka Notepad: {exc}", parent=win)

        def submit():
            value = entry.get().strip()
            if temp_path.exists():
                try:
                    file_value = temp_path.read_text(encoding="utf-8-sig").strip()
                    if file_value:
                        value = file_value
                except Exception:
                    pass
            if not value:
                messagebox.showwarning("Hook", "Teks hook kosong.", parent=win)
                return
            result["text"] = value
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except Exception:
                pass
            win.destroy()

        def cancel():
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except Exception:
                pass
            win.destroy()

        tk.Button(btns, text="Edit di Notepad (Emoji aman)", command=open_notepad, bg="#eef2ff", fg="#3730a3", relief="flat", padx=12, pady=6).pack(side="left")
        tk.Button(btns, text="Pakai Hook", command=submit, bg="#2563eb", fg="white", relief="flat", padx=12, pady=6).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Batal", command=cancel, relief="flat", bg="#e5e7eb", padx=12, pady=6).pack(side="left", padx=(8, 0))
        win.bind("<Return>", lambda e: submit())
        win.bind("<Escape>", lambda e: cancel())
        self.wait_window(win)
        return result["text"]

    def run_hook(self):
        self.refresh_hook_targets()
        selected = self.hook_target_var.get()
        target = self._hook_map.get(selected) if hasattr(self, "_hook_map") else None
        if not target or not target.exists():
            messagebox.showinfo("Hook", "Pilih video ready dulu dari daftar Hook.\n\nKalau daftar kosong, klik Run Program dulu.")
            return
        hook_text = self._ask_hook_text(target)
        if hook_text is None:
            return
        hook_file = None
        try:
            fd, temp_name = tempfile.mkstemp(prefix="roman_hook_", suffix=".txt")
            hook_file = Path(temp_name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
                fh.write(hook_text)
        except Exception as exc:
            if hook_file and hook_file.exists():
                try:
                    hook_file.unlink()
                except Exception:
                    pass
            messagebox.showerror("Hook", f"Gagal menyiapkan teks hook: {exc}")
            return
        cmd = [str(PY), str(SCRIPTS_DIR / "add_hook.py"), str(target), "--hook-file", str(hook_file)]
        self._run_commands([cmd], "Hook", done_message=f"Hook selesai: {target.name}", cleanup_files=[hook_file])

    def run_upload(self):
        cfg = read_config()
        review_only = bool(cfg.get("upload_review_only", True))  # UI default safe
        state = safe_load_state()
        processed = state.get("processed", {}) if isinstance(state.get("processed"), dict) else {}
        target = None
        if READY_DIR.exists():
            for p in sorted(READY_DIR.glob("*.mp4")):
                if not p.is_file() or p.stat().st_size == 0:
                    continue
                entry = processed.get(p.stem)
                if isinstance(entry, dict) and (entry.get("youtube_video_id") or entry.get("uploaded_at")):
                    continue
                target = p
                break
        if target is None:
            messagebox.showinfo("Upload", "Tidak ada clip siap upload di ready/ (atau semua sudah tercatat terupload).")
            return

        if review_only:
            if not messagebox.askyesno("Upload (Review aman)", f"Mode aman aktif (review only).\n\nFile: {target.name}\n\nAksi: simulasi upload (dry-run), TIDAK upload nyata.\nLanjutkan?"):
                return
            self._run_commands([[str(PY), str(SCRIPTS_DIR / "upload.py"), "--file", str(target), "--dry-run", "--no-cooldown"]], "Upload Review", done_message=f"Review upload selesai: {target.name}")
            return

        if not messagebox.askyesno("Upload NYATA", f"Mode upload nyata AKTIF.\n\nFile: {target.name}\n\nIni akan mengupload ke YouTube. Lanjutkan?"):
            return
        self._run_commands([[str(PY), str(SCRIPTS_DIR / "upload.py"), "--file", str(target), "--no-cooldown"]], "Upload", done_message=f"Upload selesai: {target.name}")

    def open_settings(self):
        win = tk.Toplevel(self)
        win.title("Advanced Settings")
        win.geometry("760x560")
        win.configure(bg="#f6f7fb")
        win.transient(self)

        tk.Label(win, text="Advanced Settings", font=("Segoe UI", 14, "bold"), bg="#f6f7fb", fg="#111").pack(anchor="w", padx=18, pady=(14, 2))
        tk.Label(win, text="Pengaturan lanjutan. Yang umum sudah ada di layar utama.", font=("Segoe UI", 9), bg="#f6f7fb", fg="#666").pack(anchor="w", padx=18, pady=(0, 8))

        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=14, pady=8)

        general = tk.Frame(nb, bg="white", padx=14, pady=14)
        nb.add(general, text="General")
        cfg = read_config()
        review_var = tk.BooleanVar(value=bool(cfg.get("upload_review_only", True)))
        tk.Checkbutton(general, text="Upload review-only (AMAN, disarankan). Jika mati = Upload akan benar-benar upload.", variable=review_var, bg="white", anchor="w", justify="left", wraplength=680).pack(anchor="w", pady=6)
        tk.Label(general, text="Privacy default:", bg="white").pack(anchor="w", pady=(10, 2))
        privacy_var = tk.StringVar(value=str(cfg.get("youtube_privacy_status", "public")))
        ttk.Combobox(general, textvariable=privacy_var, values=["public", "unlisted", "private"], state="readonly", width=20).pack(anchor="w")

        def save_general():
            try:
                write_config_merge({
                    "upload_review_only": bool(review_var.get()),
                    "youtube_privacy_status": privacy_var.get().strip() or "public",
                })
                messagebox.showinfo("Settings", "Settings disimpan.", parent=win)
            except Exception as exc:
                messagebox.showerror("Settings", f"Gagal simpan: {exc}", parent=win)
        tk.Button(general, text="Simpan", command=save_general, bg="#2563eb", fg="white", relief="flat", padx=12, pady=6).pack(anchor="w", pady=18)
        tk.Label(general, text="Catatan: secret/token YouTube tidak ditampilkan di sini.", bg="white", fg="#777").pack(anchor="w")

        urls = tk.Frame(nb, bg="white", padx=14, pady=14)
        nb.add(urls, text="Manual URLs")
        tk.Label(urls, text="Satu URL Twitch clip per baris (dipakai saat scrape gagal/403).", bg="white", fg="#444").pack(anchor="w")
        txt = tk.Text(urls, height=16, wrap="none", font=("Consolas", 9))
        txt.pack(fill="both", expand=True, pady=8)
        try:
            if MANUAL_URLS_FILE.exists():
                txt.insert("1.0", MANUAL_URLS_FILE.read_text(encoding="utf-8"))
        except Exception as exc:
            txt.insert("1.0", f"# Gagal baca file: {exc}")

        def save_urls():
            try:
                MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
                content = txt.get("1.0", "end").rstrip() + "\n"
                MANUAL_URLS_FILE.write_text(content, encoding="utf-8")
                messagebox.showinfo("Manual URLs", "manual_urls.txt disimpan.", parent=win)
            except Exception as exc:
                messagebox.showerror("Manual URLs", f"Gagal simpan: {exc}", parent=win)
        row = tk.Frame(urls, bg="white")
        row.pack(fill="x")
        tk.Button(row, text="Simpan URLs", command=save_urls, bg="#2563eb", fg="white", relief="flat", padx=12, pady=6).pack(side="left")

        tools = tk.Frame(nb, bg="white", padx=14, pady=14)
        nb.add(tools, text="Advanced")
        tk.Label(tools, text="Untuk debugging / akses cepat (disembunyikan dari layar utama).", bg="white", fg="#444").pack(anchor="w", pady=(0, 8))
        for label, path in [("Buka raw", RAW_DIR), ("Buka ready", READY_DIR), ("Buka final", FINAL_DIR), ("Buka logs", BASE_DIR / "logs"), ("Buka config", BASE_DIR / "config")]:
            tk.Button(tools, text=label, command=lambda p=path: self.open_path(p), relief="flat", bg="#eef2ff", fg="#3730a3", padx=10, pady=6).pack(anchor="w", pady=3)

        log_box = tk.Text(tools, height=12, wrap="word", font=("Consolas", 9))
        log_box.pack(fill="both", expand=True, pady=(10, 0))

        def load_log():
            path = LOG_FILE if LOG_FILE.exists() else APP_LOG_FILE
            log_box.delete("1.0", "end")
            if not path.exists():
                log_box.insert("1.0", "Belum ada file log.")
                return
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
                log_box.insert("1.0", "\n".join(lines))
            except Exception as exc:
                log_box.insert("1.0", f"Gagal baca log: {exc}")
        tk.Button(tools, text="Muat log terbaru", command=load_log, relief="flat", bg="#f3f4f6", padx=10, pady=6).pack(anchor="w", pady=6)
        load_log()

def main():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("roman.clip.pipeline")
    except Exception:
        pass
    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()

