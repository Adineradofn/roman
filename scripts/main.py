#!/usr/bin/env python3
r"""Unified interactive controller for Roman.

Run via roman.bat (recommended) or:
    .venv\\Scripts\\python.exe scripts\\main.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import runtime
except ImportError:
    from scripts import runtime

try:
    from app_log import APP_LOG_FILE, log_event, log_section
except ImportError:
    from scripts.app_log import APP_LOG_FILE, log_event, log_section

BASE_DIR = Path(__file__).resolve().parent.parent
VIDEOS_DIR = BASE_DIR / "videos"
RAW_DIR = VIDEOS_DIR / "raw"
READY_DIR = VIDEOS_DIR / "ready"
FINAL_DIR = VIDEOS_DIR / "final"
LOGS_DIR = BASE_DIR / "logs"
CONFIG_DIR = BASE_DIR / "config"
STATE_FILE = BASE_DIR / "data" / "state.json"
WORKFLOW_STATE_FILE = BASE_DIR / "data" / "workflow_state.json"
LOCK_FILE = LOGS_DIR / "roman.lock"
VENV_PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
PIPELINE_LOG = LOGS_DIR / "pipeline.log"

SCRIPTS = {
    "fetch": BASE_DIR / "scripts" / "fetch.py",
    "find_moments": BASE_DIR / "scripts" / "find_moments.py",
    "process": BASE_DIR / "scripts" / "process.py",
    "add_hook": BASE_DIR / "scripts" / "add_hook.py",
    "upload": BASE_DIR / "scripts" / "upload.py",
}

DEFAULT_TIMEOUTS = {
    "fetch": int(os.environ.get("ROMAN_TIMEOUT_FETCH", "900")),          # 15 min
    "find_moments": int(os.environ.get("ROMAN_TIMEOUT_VOD", "7200")),    # 2 hr (download/cut can be long)
    "process": int(os.environ.get("ROMAN_TIMEOUT_PROCESS", "14400")),    # 4 hr
    "add_hook": int(os.environ.get("ROMAN_TIMEOUT_HOOK", "1800")),       # 30 min
    "upload": int(os.environ.get("ROMAN_TIMEOUT_UPLOAD", "7200")),       # 2 hr
}

def configure_stdio() -> None:
    for name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

def banner(title: str) -> None:
    line = "=" * 40
    print()
    print(line)
    print(title.center(40))
    print(line)
    print()

def prompt(text: str) -> str:
    try:
        return input(text)
    except EOFError:
        return ""
    except KeyboardInterrupt:
        print()
        return ""

def ask_yes_no(question: str, default: str | None = None) -> bool:
    suffix = " [Y/N]: " if default is None else (" [Y/n]: " if default.lower() == "y" else " [y/N]: ")
    while True:
        ans = prompt(question + suffix).strip()
        if not ans and default:
            ans = default
        if ans.lower() in ("y", "yes"):
            return True
        if ans.lower() in ("n", "no"):
            return False
        print("Please answer Y or N.")

def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def load_json_file(path: Path, default):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data
    except Exception:
        return default

def save_json_file(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)

def load_json_file_detailed(path: Path, default):
    """Load JSON with explicit error info; does not silently reset callers."""
    if not path.exists():
        return default, None
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as e:
        return default, f"{type(e).__name__}: {e}"

def backup_corrupted_file(path: Path) -> Path | None:
    if not path.exists():
        return None
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(f"{path.stem}.corrupt-{ts}{path.suffix}")
    try:
        shutil.copy2(path, backup)
        return backup
    except Exception:
        return None

def load_workflow_state() -> dict:
    data, err = load_json_file_detailed(WORKFLOW_STATE_FILE, {})
    if err:
        backup = backup_corrupted_file(WORKFLOW_STATE_FILE)
        log_event(
            f"workflow_state.json is corrupted and was NOT silently reset ({err}). Backup: {backup.name if backup else 'none'}",
            echo=True,
        )
        data = {"_corrupted_backup": str(backup) if backup else None, "runs": [], "clips": {}}
    if not isinstance(data, dict):
        data = {"runs": [], "clips": {}}
    if not isinstance(data.get("runs"), list):
        data["runs"] = []
    if not isinstance(data.get("clips"), dict):
        data["clips"] = {}
    return data

def save_workflow_state(data: dict) -> None:
    runs = data.get("runs")
    if isinstance(runs, list) and len(runs) > 100:
        data["runs"] = runs[-100:]
    save_json_file(WORKFLOW_STATE_FILE, data)

def workflow_record_clip(clip_id: str, **updates) -> None:
    data = load_workflow_state()
    clips = data.setdefault("clips", {})
    entry = clips.get(clip_id)
    if not isinstance(entry, dict):
        entry = {"clip_id": clip_id, "created_at": now_iso()}
        clips[clip_id] = entry
    for k, v in updates.items():
        if v is None:
            continue
        entry[k] = v
    entry["updated_at"] = now_iso()
    save_workflow_state(data)

def set_step_result(results: dict, key: str, status: str, *, reason: str | None = None, **extra) -> dict:
    results[key] = status
    step = {"status": status, "updated_at": now_iso()}
    if reason:
        step["reason"] = reason
    step.update(extra)
    results.setdefault("step_details", {})[key] = step
    if status == "FAILED":
        results.setdefault("failures", []).append({"step": key, "reason": reason or "failed", "at": now_iso()})
    return step

def sync_workflow_from_state() -> None:
    """Mirror key state.json info into workflow_state.json (non-destructive)."""
    st, err = load_json_file_detailed(STATE_FILE, {})
    if err or not isinstance(st, dict):
        return
    processed = st.get("processed", {})
    if not isinstance(processed, dict):
        return
    wf = load_workflow_state()
    clips = wf.setdefault("clips", {})
    changed = False
    for clip_id, entry in processed.items():
        if not isinstance(entry, dict):
            continue
        dst = clips.get(clip_id)
        if not isinstance(dst, dict):
            dst = {"clip_id": clip_id, "created_at": now_iso()}
            clips[clip_id] = dst
            changed = True
        mapping = {
            "original_clip": Path(entry["file"]).name if isinstance(entry.get("file"), str) and entry.get("file") else None,
            "ready_file": Path(entry["ready_file"]).name if isinstance(entry.get("ready_file"), str) and entry.get("ready_file") else None,
            "processing_status": entry.get("status") or ("ready" if entry.get("ready_file") else None),
            "processed_at": entry.get("processed_at"),
            "upload_status": "uploaded" if (entry.get("uploaded_at") or entry.get("youtube_video_id")) else ("failed" if entry.get("status") == "failed" else None),
            "uploaded_at": entry.get("uploaded_at"),
            "youtube_video_id": entry.get("youtube_video_id"),
        }
        for k, v in mapping.items():
            if v is not None and dst.get(k) != v:
                dst[k] = v
                changed = True
    if changed:
        save_workflow_state(wf)

def _pid_is_running(pid: int) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        SYNCHRONIZE = 0x00100000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, 0, pid)
        if not handle:
            return False
        try:
            STILL_ACTIVE = 259
            code = wintypes.DWORD()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)) == 0:
                return False
            return code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        try:
            os.kill(pid, 0)
            return True
        except Exception:
            return False

def _windows_process_start_time(pid: int) -> str | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)
        if not handle:
            return None
        try:
            creation = wintypes.FILETIME()
            exit_t = wintypes.FILETIME()
            kernel_t = wintypes.FILETIME()
            user_t = wintypes.FILETIME()
            ok = kernel32.GetProcessTimes(handle, ctypes.byref(creation), ctypes.byref(exit_t), ctypes.byref(kernel_t), ctypes.byref(user_t))
            if ok == 0:
                return None
            val = ((creation.dwHighDateTime << 32) | creation.dwLowDateTime)
            if val <= 0:
                return None
            epoch_1601 = 116444736000000000
            secs = (val - epoch_1601) / 10_000_000
            return datetime.fromtimestamp(secs, tz=timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None

def _process_image_name(pid: int) -> str | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)
        if not handle:
            return None
        try:
            buf = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(buf))
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return buf.value
            return None
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None

def _read_lock(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def _lock_is_stale(lock_data: dict) -> tuple[bool, str]:
    pid = lock_data.get("pid")
    if not isinstance(pid, int):
        return True, "lock has no valid PID"
    if not _pid_is_running(pid):
        return True, f"PID {pid} is not running"

    recorded_start = lock_data.get("process_start_time")
    current_start = _windows_process_start_time(pid)
    if recorded_start and current_start:
        if recorded_start != current_start:
            return True, f"PID {pid} reused (start time mismatch)"
        if lock_data.get("app") == "roman":
            return False, f"PID {pid} is running (same process start time; app=roman)"
        return False, f"PID {pid} is running (same start time)"

    image = _process_image_name(pid)
    if image:
        return False, f"PID {pid} is running ({Path(image).name}); ownership unverified"
    return False, f"PID {pid} is running; ownership unverified"

def acquire_lock() -> bool:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "pid": os.getpid(),
        "started_at": now_iso(),
        "process_start_time": _windows_process_start_time(os.getpid()),
        "process_name": Path(_process_image_name(os.getpid()) or sys.executable).name,
        "app": "roman",
        "cwd": str(BASE_DIR),
        "script": Path(__file__).name,
    }

    def _try_create() -> bool:
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        except OSError as e:
            log_event(f"Could not create lock file: {e}", echo=True)
            return False
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(payload, indent=2))
        except Exception as e:
            try:
                os.close(fd)
            except Exception:
                pass
            try:
                cur = _read_lock(LOCK_FILE)
                if cur.get("pid") == os.getpid():
                    LOCK_FILE.unlink(missing_ok=True)
            except Exception:
                pass
            log_event(f"Could not write lock file: {e}", echo=True)
            return False
        return True

    if _try_create():
        return True

    old = _read_lock(LOCK_FILE)
    stale, reason = _lock_is_stale(old)
    if not stale:
        log_event(f"Another Roman run appears active ({reason}; lock: {LOCK_FILE.name}).", echo=True)
        log_event("If this is wrong, confirm no Roman process is running, then remove the stale lock file manually.", echo=True)
        return False

    log_event(f"Detected stale lock ({reason}). Removing stale lock.", echo=True)
    try:
        old2 = _read_lock(LOCK_FILE)
        stale2, reason2 = _lock_is_stale(old2)
        if not stale2:
            log_event(f"Lock is no longer stale ({reason2}); not removing.", echo=True)
            return False
        LOCK_FILE.unlink(missing_ok=True)
    except FileNotFoundError:
        pass
    except Exception as e:
        log_event(f"Could not remove stale lock: {e}", echo=True)
        return False

    if _try_create():
        return True
    log_event("Could not acquire lock after stale-lock cleanup (another process may have started).", echo=True)
    return False

def release_lock() -> None:
    try:
        if not LOCK_FILE.exists():
            return
        data = _read_lock(LOCK_FILE)
        if data.get("pid") != os.getpid():
            return
        my_start = _windows_process_start_time(os.getpid())
        lock_start = data.get("process_start_time")
        if my_start and lock_start and my_start != lock_start:
            return
        if data.get("app") not in (None, "roman"):
            return
        LOCK_FILE.unlink(missing_ok=True)
    except Exception:
        pass

def _decode_output_bytes(data: bytes) -> str:
    if not data:
        return ""
    for enc in ("utf-8", "utf-8-sig", "cp1252", "cp850", "mbcs"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="replace")

def run_script(name: str, args: list[str] | None = None, *, timeout: int | None = None, capture_output: bool = True) -> dict:
    """Run a pipeline script, stream output to console, append raw output to pipeline.log.

    Returns dict: {ok, exit_code, timed_out, interrupted, error, command, name, output}.
    Never raises for normal subprocess failures.
    """
    script = SCRIPTS[name]
    cmd = [str(VENV_PY), str(script), *(args or [])]
    pretty = " ".join(cmd[1:])
    if timeout is None:
        timeout = DEFAULT_TIMEOUTS.get(name)
    log_event(f"Running: {pretty}" + (f" (timeout={timeout}s)" if timeout else ""))
    print(f"> {pretty}")
    print()

    result = {
        "name": name,
        "command": pretty,
        "ok": False,
        "exit_code": None,
        "timed_out": False,
        "interrupted": False,
        "error": None,
        "timeout_seconds": timeout,
        "output": "",
    }
    output_chunks: list[str] = []
    output_limit = 2_000_000
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=False,
            bufsize=0,
        )
        assert proc.stdout is not None
        log_fp = None
        try:
            LOGS_DIR.mkdir(parents=True, exist_ok=True)
            log_fp = APP_LOG_FILE.open("ab")
        except Exception:
            log_fp = None

        def _pump():
            while True:
                chunk = proc.stdout.read(4096)
                if not chunk:
                    break
                text = _decode_output_bytes(chunk)
                if capture_output:
                    current = sum(len(c) for c in output_chunks)
                    if current < output_limit:
                        output_chunks.append(text[: max(0, output_limit - current)])
                try:
                    print(text, end="")
                except Exception:
                    try:
                        sys.stdout.buffer.write(chunk)
                        sys.stdout.flush()
                    except Exception:
                        pass
                if log_fp:
                    try:
                        log_fp.write(chunk)
                        log_fp.flush()
                    except Exception:
                        pass

        t = threading.Thread(target=_pump, daemon=True)
        t.start()
        try:
            code = int(proc.wait(timeout=timeout))
        except subprocess.TimeoutExpired:
            result["timed_out"] = True
            result["error"] = f"timeout after {timeout}s"
            log_event(f"{name} timed out after {timeout}s; terminating process.", echo=True)
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                proc.wait(timeout=10)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
            code = proc.returncode if proc.returncode is not None else 124
        t.join(timeout=5)
        if log_fp:
            try:
                log_fp.write(b"\n")
                log_fp.flush()
                log_fp.close()
            except Exception:
                pass
        result["exit_code"] = int(code) if code is not None else 1
        result["ok"] = result["exit_code"] == 0 and not result["timed_out"]
        result["output"] = "".join(output_chunks)
    except KeyboardInterrupt:
        result["interrupted"] = True
        result["error"] = "interrupted by user"
        result["exit_code"] = 130
        result["output"] = "".join(output_chunks)
        log_event(f"{name} interrupted by user.", echo=True)
        return result
    except Exception as e:
        result["error"] = f"failed to start: {e}"
        result["exit_code"] = 1
        result["output"] = "".join(output_chunks)
        log_event(f"Failed to start {name}: {e}", echo=True)
        print(f"[ERROR] Failed to start {name}: {e}")
        return result

    if result["ok"]:
        log_event(f"{name} completed successfully (exit=0)")
        print()
        print(f"[OK] {name} finished.")
    else:
        reason = result["error"] or f"exit={result['exit_code']}"
        log_event(f"{name} failed ({reason})", echo=True)
        print()
        print(f"[ERROR] {name} failed ({reason}).")
    return result

def script_failure_reason(result: dict) -> str:
    if result.get("timed_out"):
        return f"timeout after {result.get('timeout_seconds')}s"
    if result.get("interrupted"):
        return "interrupted by user"
    if result.get("error"):
        return str(result["error"])
    return f"exit code {result.get('exit_code')}"

def file_size_mb(path: Path) -> float:
    try:
        return path.stat().st_size / 1024 / 1024
    except Exception:
        return 0.0

def list_mp4(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted([p for p in folder.glob("*.mp4") if p.is_file()], key=lambda p: p.name.lower())

def get_raw_videos() -> list[Path]:
    return list_mp4(RAW_DIR)

def ensure_dirs() -> None:
    for p in (RAW_DIR, READY_DIR, FINAL_DIR, LOGS_DIR, CONFIG_DIR):
        p.mkdir(parents=True, exist_ok=True)

def is_safe_video_file(path: Path, allowed_root: Path) -> bool:
    try:
        resolved = path.resolve()
        root = allowed_root.resolve()
        return resolved.exists() and resolved.is_file() and resolved.suffix.lower() == ".mp4" and root in resolved.parents
    except Exception:
        return False

def cleanup_temp_ass_files() -> None:
    for folder in (READY_DIR, FINAL_DIR):
        if not folder.exists():
            continue
        for p in folder.glob("*.hook.ass"):
            try:
                p.unlink(missing_ok=True)
                log_event(f"Cleaned temp subtitle file: {p.name}")
            except Exception:
                pass

def snapshot_paths(folder: Path, pattern: str = "*.mp4") -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    if not folder.exists():
        return snap
    for p in folder.glob(pattern):
        if not p.is_file():
            continue
        try:
            st = p.stat()
            snap[str(p.resolve()).lower()] = (st.st_size, st.st_mtime_ns)
        except Exception:
            pass
    return snap

def detect_new_mp4_files(folder: Path, before: dict[str, tuple[int, int]]) -> list[Path]:
    after = snapshot_paths(folder, "*.mp4")
    new_paths: list[Path] = []
    for key, meta in after.items():
        if key not in before:
            new_paths.append(Path(key))
            continue
        if before[key] != meta:
            log_event(f"Detected changed existing file during scan (will not auto-select): {Path(key).name}")
    by_lower = {str(p.resolve()).lower(): p for p in list_mp4(folder)}
    return [by_lower[k] for k in sorted(by_lower.keys()) if k in {str(p).lower() for p in new_paths} and k in by_lower]

def parse_saved_clip_paths_from_output(output: str) -> list[Path]:
    """Parse find_moments.py cut output lines: 'Saved: raw/<name>'."""
    found: list[Path] = []
    for line in (output or "").splitlines():
        m = re.search(r"Saved:\s+(?:raw[\\/])?([^\r\n]+?\.mp4)\s*$", line.strip(), re.IGNORECASE)
        if not m:
            continue
        name = Path(m.group(1)).name
        candidate = RAW_DIR / name
        if candidate.exists() and candidate.is_file():
            found.append(candidate.resolve())
    uniq: list[Path] = []
    seen = set()
    for p in found:
        k = str(p).lower()
        if k in seen:
            continue
        seen.add(k)
        uniq.append(p)
    return uniq

def preflight() -> list[str]:
    issues: list[str] = []
    if not VENV_PY.exists():
        issues.append(f"Missing venv Python: {VENV_PY}")
    for _, path in SCRIPTS.items():
        if not path.exists():
            issues.append(f"Missing script: {path.name}")
    if shutil.which("ffmpeg") is None:
        issues.append("ffmpeg not found (needed for rendering/cutting/hooks). Run setup.bat to install it.")
    if shutil.which("ffprobe") is None:
        issues.append("ffprobe not found on PATH (needed for duration/probing)")
    return issues

def source_menu() -> str:
    banner("ROMAN")
    print("Select video source:")
    print("[1] Fetch Twitch clips")
    print("[2] Scan a VOD URL")
    print("[3] Use existing clips in videos/raw/")
    print("[0] Exit")
    print()
    return prompt("Select option: ").strip()


def parse_main_args(argv=None):
    args = {"vod_url": None, "source": None}
    raw = list(argv if argv is not None else sys.argv[1:])
    i = 0
    while i < len(raw):
        token = raw[i]
        if token == "--vod-url" and i + 1 < len(raw):
            args["vod_url"] = raw[i + 1].strip()
            i += 2
            continue
        if token == "--source" and i + 1 < len(raw):
            args["source"] = raw[i + 1].strip()
            i += 2
            continue
        i += 1
    return args


def step_vod_url(url: str) -> tuple[str, list[Path], str | None]:
    banner("STEP 1 - VOD URL (SEGMENT ONLY)")
    print("Detecting highlight candidates and downloading only selected sections...")
    print(f"URL: {url}")
    log_event(f"Video source selected: vod_url ({url})")
    if not (fetch_module.is_twitch_vod(url) or fetch_module.is_youtube_video(url)):
        reason = "Invalid VOD/YouTube URL."
        print(reason)
        return "FAILED", [], reason
    before = snapshot_paths(RAW_DIR, "*.mp4")
    vod_match = fetch_module.VOD_URL_RE.search(url)
    vod_id = vod_match.group(1) if vod_match else f"vod_{abs(hash(url)) % 10**8}"
    clip_id = f"vod_{vod_id}"
    path, error = fetch_module.download_clip(clip_id, url, sections=None)
    new_files = detect_new_mp4_files(RAW_DIR, before)
    if path is None:
        reason = error or "VOD segment download failed"
        print(f"FAILED: {reason}")
        return "FAILED", new_files, reason
    state = fetch_module.load_state()
    processed = state.setdefault("processed", {})
    entry = processed.setdefault(clip_id, {})
    entry.update({"url": url, "source": "vod_segment", "downloaded_at": now_iso()})
    fetch_module.save_state(state)
    print(f"Saved segment clip: {path.name}")
    return "SUCCESS", new_files or [path], None

def step_fetch() -> tuple[str, list[Path], str | None]:
    banner("STEP 1 - FETCH TWITCH CLIPS")
    print("Running existing fetch.py (TwitchTracker scrape + manual_urls.txt fallback)...")
    print()
    log_event("Video source selected: fetch (Twitch clips)")
    before = snapshot_paths(RAW_DIR, "*.mp4")
    result = run_script("fetch", [])
    new_files = detect_new_mp4_files(RAW_DIR, before)
    raw_videos = get_raw_videos()

    if not result["ok"]:
        reason = script_failure_reason(result)
        if not raw_videos:
            print()
            print("Fetch failed and no clips are available in videos/raw/.")
        else:
            print()
            print(f"Fetch failed ({reason}). Existing raw clips were left untouched.")
        return "FAILED", raw_videos, reason

    if new_files:
        print(f"New clips downloaded this run: {len(new_files)}")
        for p in new_files:
            print(f"- {p.name}")
        return "SUCCESS", new_files, None

    if not raw_videos:
        print()
        print("No new clip was downloaded and no clips are available in raw/. Check manual_urls.txt / TwitchTracker availability / logs.")
        log_event("Fetch produced no new clips and raw/ is empty", echo=True)
        return "FAILED", [], "no new clips downloaded and raw/ is empty"

    print()
    print("No new clip was downloaded in this run.")
    print("Existing clips in raw/ were left untouched. Choose option 3 to process existing raw clips.")
    log_event("Fetch completed but produced no new clips; existing raw clips were not auto-processed", echo=True)
    return "NO_NEW_CLIPS", raw_videos, "no new clips downloaded"

def step_scan_vod() -> tuple[str, list[Path], str | None]:
    banner("STEP 1 - VOD INPUT")
    print("Paste a Twitch VOD URL.")
    print("Example: https://www.twitch.tv/videos/1234567890")
    print()
    log_event("Video source selected: VOD scan")
    url = prompt("VOD URL: ").strip()
    if not url:
        print("No URL entered.")
        return "SKIPPED", [], "no URL entered"
    if not (url.lower().startswith("http://") or url.lower().startswith("https://")):
        print("Invalid URL. Please paste a full http/https VOD URL.")
        return "FAILED", [], "invalid VOD URL"

    before = snapshot_paths(RAW_DIR, "*.mp4")
    result = run_script("find_moments", [url, "--cut"])
    new_files = detect_new_mp4_files(RAW_DIR, before)
    parsed = parse_saved_clip_paths_from_output(result.get("output", ""))
    selected: list[Path] = []
    seen = set()
    for p in [*parsed, *new_files]:
        rp = p.resolve()
        k = str(rp).lower()
        if k in seen or not rp.exists():
            continue
        seen.add(k)
        selected.append(rp)

    if not result["ok"]:
        reason = script_failure_reason(result)
        if selected:
            print()
            print(f"VOD scan reported an error ({reason}), but {len(selected)} clip(s) were created in this run. Existing raw clips will remain untouched.")
            for p in selected:
                print(f"- {p.name}")
            return "SUCCESS", selected, None
        print()
        print(f"VOD scan failed ({reason}). No current-run clips will be processed.")
        return "FAILED", [], reason

    if not selected:
        print("No new clips were produced by this VOD scan. Existing raw clips were left untouched.")
        log_event("VOD scan produced no new clips; skipping processing", echo=True)
        return "NO_NEW_CLIPS", [], "VOD scan produced no clips"

    print(f"Current VOD scan produced {len(selected)} clip(s):")
    for p in selected:
        print(f"- {p.name}")
    print("Only these clips will be processed. Existing raw clips are untouched.")
    return "SUCCESS", selected, None

def step_use_existing_raw() -> tuple[str, list[Path], str | None]:
    banner("STEP 1 - USE EXISTING RAW CLIPS")
    log_event("Video source selected: existing raw clips")
    raw_videos = get_raw_videos()
    if not raw_videos:
        print("No .mp4 files found in raw/.")
        print("Add clips to raw/ or choose another source.")
        return "FAILED", [], "no existing raw clips"
    print(f"Found {len(raw_videos)} clip(s) in raw/:")
    for p in raw_videos:
        print(f"- {p.name}")
    return "SUCCESS", raw_videos, None

def process_selected_clips(raw_videos: list[Path], *, source: str) -> str:
    """Process only the selected raw clips.

    Important: process.py scans raw/ globally. For option 2 we isolate by
    temporarily moving other raw mp4 files out of raw/ and restoring them after.
    This preserves files and avoids processing unrelated old clips.
    """
    if not raw_videos:
        print("No clips selected for processing.")
        return "SKIPPED"

    selected = []
    seen = set()
    for p in raw_videos:
        rp = p.resolve()
        if rp.suffix.lower() != ".mp4" or not rp.exists():
            continue
        k = str(rp).lower()
        if k in seen:
            continue
        if RAW_DIR.resolve() not in rp.parents:
            log_event(f"Skipping selected file outside raw/: {rp}", echo=True)
            continue
        seen.add(k)
        selected.append(rp)
    if not selected:
        print("No valid selected clips found in raw/.")
        return "FAILED"

    banner("STEP 2 - PROCESS CLIPS")
    print("The following clips will be processed:")
    for p in selected:
        print(f"- {p.name}")
    print()
    if not ask_yes_no("Start processing these clips?", default="y"):
        print("Processing skipped by user.")
        log_event("Processing skipped by user")
        return "SKIPPED"

    moved_aside: list[tuple[Path, Path]] = []
    temp_hold: Path | None = None
    isolate = source == "scan_vod_url"
    try:
        if isolate:
            temp_hold = LOGS_DIR / f"_processing_isolation_{os.getpid()}_{int(time.time())}"
            temp_hold.mkdir(parents=True, exist_ok=False)
            selected_keys = {str(p).lower() for p in selected}
            for p in list_mp4(RAW_DIR):
                if str(p.resolve()).lower() in selected_keys:
                    continue
                dest = temp_hold / p.name
                if dest.exists():
                    dest = temp_hold / f"{p.stem}_{int(time.time()*1000)}{p.suffix}"
                shutil.move(str(p), str(dest))
                moved_aside.append((dest, p))
            if moved_aside:
                log_event(f"Isolated {len(moved_aside)} unrelated raw clip(s) during VOD processing; they will be restored.")

        result = run_script("process", [])
        sync_workflow_from_state()
        return "SUCCESS" if result["ok"] else "FAILED"
    finally:
        restore_errors = []
        for src, dest in reversed(moved_aside):
            try:
                if dest.exists():
                    restore_errors.append(f"restore conflict for {dest.name}")
                    continue
                shutil.move(str(src), str(dest))
            except Exception as e:
                restore_errors.append(f"{dest.name}: {e}")
        if moved_aside:
            log_event(f"Restored {len(moved_aside) - len(restore_errors)}/{len(moved_aside)} isolated raw clip(s).")
        for err in restore_errors:
            log_event(f"Restore warning: {err}", echo=True)
        if temp_hold is not None:
            try:
                temp_hold.rmdir()
            except Exception:
                pass

def hook_output_path_for(source_video: Path) -> Path:
    candidate = FINAL_DIR / f"{source_video.stem}.mp4"
    if not candidate.exists():
        return candidate
    stem = source_video.stem
    n = 2
    while True:
        c = FINAL_DIR / f"{stem}_{n}.mp4"
        if not c.exists():
            return c
        n += 1

def add_hook_to_video(video_path: Path) -> tuple[bool, Path | None, str | None]:
    while True:
        print()
        print(f"Selected: {video_path.name}")
        hook_text = prompt("Enter hook text: ").strip()
        if not hook_text:
            print("Hook text cannot be empty.")
            if not ask_yes_no("Try again?", default="y"):
                return False, None, "empty hook text"
            continue

        out_path = hook_output_path_for(video_path)
        if out_path.exists():
            print(f"Output already exists: {out_path.name}")
            if not ask_yes_no("Choose a different automatic name and continue?", default="y"):
                return False, None, "output name conflict"
            out_path = hook_output_path_for(out_path)

        fd, temp_name = tempfile.mkstemp(prefix="roman_hook_", suffix=".txt")
        os.close(fd)
        temp_path = Path(temp_name)
        try:
            temp_path.write_text(hook_text, encoding="utf-8")
            log_event(f"Hook generation started for: {video_path.name}")
            result = run_script("add_hook", [str(video_path), "--hook-file", str(temp_path), "-o", str(out_path)])
        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except Exception:
                pass

        if result["ok"] and out_path.exists():
            log_event(f"Hook generation completed: {video_path.name} -> {out_path.name}")
            workflow_record_clip(
                video_path.stem,
                original_clip=video_path.name,
                ready_file=video_path.name,
                hook_file=out_path.name,
                hook_status="generated",
                hook_generated_at=now_iso(),
                hook_error=None,
            )
            return True, out_path, None

        reason = script_failure_reason(result)
        log_event(f"Hook generation failed for {video_path.name}: {reason}", echo=True)
        workflow_record_clip(
            video_path.stem,
            original_clip=video_path.name,
            ready_file=video_path.name,
            hook_status="failed",
            hook_failed_at=now_iso(),
            hook_error=reason,
        )
        if not ask_yes_no("Hook step failed. Try again for this video?", default="n"):
            return False, None, reason

def step_hooks() -> dict:
    banner("STEP 3 - ADD HOOK (OPTIONAL)")
    ready_videos = list_mp4(READY_DIR)
    if not ready_videos:
        print("No rendered videos found in ready/. Skipping hook step.")
        return {"status": "SKIPPED", "hooked": 0, "failed": 0, "reason": "no ready videos"}

    if not ask_yes_no("Do you want to add a hook to a video?", default="n"):
        print("Hook step skipped.")
        log_event("Hook step skipped by user")
        return {"status": "SKIPPED", "hooked": 0, "failed": 0, "reason": "user skipped"}

    hooked = 0
    failed = 0
    failures: list[dict] = []
    while True:
        chosen = choose_from_list(ready_videos, "Ready videos")
        if chosen is None:
            break
        ok, out_path, reason = add_hook_to_video(chosen)
        if ok:
            hooked += 1
        else:
            failed += 1
            failures.append({"file": chosen.name, "reason": reason or "hook failed", "at": now_iso()})
        print()
        print("What next?")
        print("[1] Add hook to another video")
        print("[2] Finish hook step")
        print()
        nxt = prompt("Select option: ").strip().lower()
        if nxt == "1":
            continue
        if nxt == "2":
            break
        print("Returning to hook menu...")

    if failed > 0 and hooked > 0:
        status = "PARTIAL"
    elif failed > 0:
        status = "FAILED"
    elif hooked > 0:
        status = "SUCCESS"
    else:
        status = "SKIPPED"
    return {"status": status, "hooked": hooked, "failed": failed, "failures": failures}

def print_video_options(videos: list[Path], *, state: dict | None = None) -> None:
    state = state if isinstance(state, dict) else load_json_file(STATE_FILE, {})
    processed = state.get("processed", {}) if isinstance(state, dict) else {}
    if not isinstance(processed, dict):
        processed = {}
    for idx, p in enumerate(videos, start=1):
        entry = processed.get(p.stem, {})
        uploaded = isinstance(entry, dict) and bool(entry.get("uploaded_at") or entry.get("youtube_video_id"))
        mark = " [LOCAL-UPLOAD-RECORD]" if uploaded else ""
        print(f"[{idx}] {p.name} ({file_size_mb(p):.1f} MB){mark}")

def choose_from_list(items: list[Path], title: str, *, allow_back: bool = True, state: dict | None = None) -> Path | None:
    if not items:
        print(f"No videos found in {title}.")
        return None
    while True:
        print()
        print(f"{title}:")
        print_video_options(items, state=state)
        print("[0] Back" if allow_back else "[0] Cancel")
        print()
        choice = prompt("Select a video: ").strip()
        if choice == "0":
            return None
        if choice.isdigit():
            n = int(choice)
            if 1 <= n <= len(items):
                return items[n - 1]
        print("Invalid selection. Try again.")

def load_config() -> dict:
    data = load_json_file(CONFIG_DIR / "config.json", {})
    return data if isinstance(data, dict) else {}

def resolve_credential_path(name_or_path: str, default_name: str) -> Path | None:
    """Match upload.py behavior: configured path may be absolute/relative; also check root/config."""
    raw = name_or_path.strip() if isinstance(name_or_path, str) and name_or_path.strip() else default_name
    p = Path(raw)
    candidates = []
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.append(BASE_DIR / p)
        candidates.append(CONFIG_DIR / p)
    candidates.append(BASE_DIR / default_name)
    candidates.append(CONFIG_DIR / default_name)
    seen = set()
    for c in candidates:
        key = str(c).lower()
        if key in seen:
            continue
        seen.add(key)
        if c.exists() and c.is_file():
            return c
    return None

def youtube_config_status() -> tuple[bool, str]:
    config = load_config()
    client_name = config.get("youtube_client_secrets", "client_secrets.json")
    token_name = config.get("youtube_token", "token.json")
    client = resolve_credential_path(client_name if isinstance(client_name, str) else "client_secrets.json", "client_secrets.json")
    token = resolve_credential_path(token_name if isinstance(token_name, str) else "token.json", "token.json")
    if client is None:
        return False, "missing YouTube client secrets (expected config/client_secrets.json; or set youtube_client_secrets in config/config.json)"
    if token is None:
        return True, f"client secrets found ({client.name}); OAuth token will be created on first real upload (console flow)"
    return True, f"configured (client: {client.name}, token: {token.name})"

def get_upload_candidates() -> list[tuple[str, Path]]:
    out: list[tuple[str, Path]] = []
    for p in list_mp4(READY_DIR):
        out.append(("videos/ready", p))
    for p in list_mp4(FINAL_DIR):
        out.append(("videos/final", p))
    return out

def upload_state_for_path(path: Path, state: dict) -> dict | None:
    processed = state.get("processed", {}) if isinstance(state, dict) else {}
    if not isinstance(processed, dict):
        return None
    entry = processed.get(path.stem)
    if isinstance(entry, dict):
        return entry
    name = path.name.lower()
    for v in processed.values():
        if not isinstance(v, dict):
            continue
        for key in ("ready_file", "file", "hook_file", "final_file"):
            val = v.get(key)
            if isinstance(val, str) and Path(val).name.lower() == name:
                return v
    return None

def is_uploaded_entry(entry: dict | None) -> bool:
    return isinstance(entry, dict) and bool(entry.get("uploaded_at") or entry.get("youtube_video_id"))

def upload_record_source(entry: dict | None) -> str:
    if not is_uploaded_entry(entry):
        return "no-local-upload-record"
    if isinstance(entry, dict) and entry.get("youtube_video_id"):
        return "local-state-record (youtube_video_id present)"
    return "local-state-record (uploaded_at present)"

def print_upload_options(candidates: list[tuple[str, Path]], state: dict) -> None:
    for idx, (folder, p) in enumerate(candidates, start=1):
        entry = upload_state_for_path(p, state)
        uploaded = is_uploaded_entry(entry)
        mark = " [LOCAL-UPLOAD-RECORD]" if uploaded else " [NO-LOCAL-UPLOAD-RECORD]"
        vid = f" (youtube_id={entry.get('youtube_video_id')})" if uploaded and isinstance(entry, dict) and entry.get('youtube_video_id') else ""
        print(f"[{idx}] [{folder}] {p.name} ({file_size_mb(p):.1f} MB){mark}{vid}")

def choose_upload_video() -> Path | None:
    candidates = get_upload_candidates()
    if not candidates:
        print("No rendered videos found in ready/ or final/.")
        return None
    state = load_json_file(STATE_FILE, {})
    if not isinstance(state, dict):
        state = {}

    stems_ready = {p.stem for folder, p in candidates if folder.endswith("ready")}
    stems_final = {p.stem for folder, p in candidates if folder.endswith("final")}
    conflicts = stems_ready & stems_final

    while True:
        print()
        print("Upload source folders: videos/ready/ and videos/final/")
        print("Note: upload history is based on local state records only; it cannot prove YouTube has never seen this file.")
        if conflicts:
            print(f"Warning: {len(conflicts)} clip(s) exist in both videos/ready/ and videos/final/ with the same name. Uploading both versions can create duplicate YouTube videos.")
        print("Available videos:")
        print_upload_options(candidates, state)
        print("[0] Back")
        print()
        choice = prompt("Select a video to upload: ").strip()
        if choice == "0":
            return None
        if not (choice.isdigit() and 1 <= int(choice) <= len(candidates)):
            print("Invalid selection. Try again.")
            continue
        folder, selected = candidates[int(choice) - 1]
        entry = upload_state_for_path(selected, state)
        if is_uploaded_entry(entry):
            when = entry.get("uploaded_at") if isinstance(entry, dict) else None
            vid = entry.get("youtube_video_id") if isinstance(entry, dict) else None
            src = upload_record_source(entry)
            print()
            print("WARNING: Local state indicates this video was already uploaded.")
            print(f"  Record source: {src}")
            if when:
                print(f"  Uploaded at:   {when}")
            if vid:
                print(f"  YouTube ID:    {vid}")
            print("  This is not proof from YouTube API; it is only this project's local record.")
            log_event(f"Duplicate-upload warning shown for {selected.name} ({src})")
            if not ask_yes_no("Re-upload this same video anyway?", default="n"):
                print("Re-upload cancelled.")
                continue
            log_event(f"User confirmed re-upload for {selected.name}")
        else:
            print()
            print("No local upload record was found for this exact file/state entry.")
            print("That does NOT guarantee it was never uploaded to YouTube before.")
            if not ask_yes_no("Continue with upload?", default="y"):
                continue
        if selected.stem in conflicts:
            other_folder = "videos/final" if folder.endswith("ready") else "videos/ready"
            print()
            print(f"You selected the [{folder}] version of '{selected.stem}'. A same-named {other_folder} version also exists.")
            if not ask_yes_no(f"Upload only this {folder} version now?", default="y"):
                continue
        return selected

def step_youtube_upload() -> dict:
    banner("STEP 4 - YOUTUBE UPLOAD (OPTIONAL)")
    if not ask_yes_no("Do you want to upload a clip to YouTube?", default="n"):
        print("Upload skipped.")
        log_event("YouTube upload skipped by user")
        return {"status": "SKIPPED", "reason": "user skipped"}

    ok_cfg, cfg_msg = youtube_config_status()
    print(f"YouTube config: {cfg_msg}")
    log_event(f"YouTube config check: {cfg_msg}")
    if not ok_cfg:
        print("Skipping upload (missing credentials).")
        print("Expected: client_secrets.json in project root or config/, or configure youtube_client_secrets in config.json.")
        log_event("Upload skipped: missing YouTube credentials", echo=True)
        return {"status": "SKIPPED", "reason": "missing credentials"}

    chosen = choose_upload_video()
    if chosen is None:
        print("No video selected for upload.")
        return {"status": "SKIPPED", "reason": "no video selected"}
    if not is_safe_video_file(chosen, READY_DIR) and not is_safe_video_file(chosen, FINAL_DIR):
        print("Selected file is not a valid mp4 inside ready/ or final/.")
        log_event(f"Upload blocked: invalid selected file {chosen}", echo=True)
        return {"status": "FAILED", "reason": "invalid selected file"}

    title = prompt("Video title (leave blank for default): ").strip()
    description = prompt("Video description (optional): ").strip()
    privacy = prompt("Privacy (public/unlisted/private) [default: public]: ").strip().lower() or "public"
    if privacy not in {"public", "unlisted", "private"}:
        print("Invalid privacy value. Use public, unlisted, or private.")
        return {"status": "FAILED", "reason": "invalid privacy value"}
    if not ask_yes_no(f"Upload '{chosen.name}' to YouTube now?", default="n"):
        print("Upload cancelled by user.")
        log_event(f"Upload cancelled by user for {chosen.name}")
        return {"status": "SKIPPED", "reason": "user cancelled before upload"}

    args = ["--file", str(chosen), "--privacy", privacy]
    if title:
        args += ["--title", title]
    if description:
        args += ["--description", description]

    bypass_cooldown = ask_yes_no("Bypass 3-hour upload cooldown for this manual upload?", default="n")
    if bypass_cooldown:
        args += ["--no-cooldown"]
        log_event("User chose to bypass upload cooldown for manual upload.")
    else:
        log_event("Upload cooldown will be enforced by upload.py (no --no-cooldown).")

    log_event(f"Upload attempt started: file={chosen.name} privacy={privacy} bypass_cooldown={bypass_cooldown}")
    result = run_script("upload", args)
    sync_workflow_from_state()
    if result["ok"]:
        workflow_record_clip(
            chosen.stem,
            upload_status="uploaded_or_recorded_by_upload_py",
            upload_target=chosen.name,
            uploaded_via="roman",
            upload_attempted_at=now_iso(),
            upload_error=None,
        )
        log_event(f"Upload command completed for {chosen.name}")
        return {"status": "SUCCESS", "file": chosen.name}

    reason = script_failure_reason(result)
    workflow_record_clip(
        chosen.stem,
        upload_status="failed",
        upload_target=chosen.name,
        upload_failed_at=now_iso(),
        upload_error=reason,
    )
    log_event(f"Upload command failed for {chosen.name}: {reason}", echo=True)
    return {"status": "FAILED", "file": chosen.name, "reason": reason}

def print_summary(results: dict, *, source: str) -> None:
    banner("WORKFLOW SUMMARY")
    labels = [
        ("Source", source),
        ("VOD/Fetch step", results.get("source_step", "SKIPPED")),
        ("Processing", results.get("processing", "SKIPPED")),
        ("Hook generation", results.get("hooks", "SKIPPED")),
        ("YouTube upload", results.get("upload", "SKIPPED")),
    ]
    for label, status in labels:
        print(f"{label}: {status}")
    details = results.get("step_details", {})
    if isinstance(details, dict):
        for k in ("source_step", "processing", "hooks", "upload"):
            d = details.get(k)
            if isinstance(d, dict) and d.get("reason"):
                print(f"  - {k}: {d['reason']}")
    print()
    print("Output folders:")
    print(f"- Raw clips:    {RAW_DIR}")
    print(f"- Ready clips:  {READY_DIR}")
    print(f"- Final clips:  {FINAL_DIR}")
    print(f"- App log:      {PIPELINE_LOG}")
    print(f"- Workflow log: {WORKFLOW_STATE_FILE}")
    print()
    if any(v == "FAILED" for k, v in results.items() if not k.startswith("_")):
        print("One or more steps failed. Check the messages above/logs.")
    else:
        print("Workflow finished.")

def write_run_record(results: dict, source: str) -> None:
    wf = load_workflow_state()
    runs = wf.setdefault("runs", [])
    runs.append({
        "started_at": results.get("_started_at"),
        "finished_at": now_iso(),
        "source": source,
        "results": {k: v for k, v in results.items() if not k.startswith("_")},
    })
    save_workflow_state(wf)

def main() -> int:
    configure_stdio()
    ensure_dirs()
    cleanup_temp_ass_files()
    sync_workflow_from_state()
    cli = parse_main_args()

    if not acquire_lock():
        return 1

    results = {
        "_started_at": now_iso(),
        "source_step": "SKIPPED",
        "processing": "SKIPPED",
        "hooks": "SKIPPED",
        "upload": "SKIPPED",
        "step_details": {},
        "failures": [],
    }
    source = "none"
    log_section("ROMAN WORKFLOW START")
    log_event("Roman started (roman.bat/main.py)")
    try:
        issues = preflight()
        if issues:
            banner("ROMAN - SETUP CHECK")
            print("Cannot start safely:")
            for issue in issues:
                print(f"- {issue}")
            print()
            print("Fix the issues above, then run Roman again.")
            reason = "; ".join(issues)
            log_event("Preflight failed: " + reason, echo=True)
            set_step_result(results, "source_step", "FAILED", reason=reason)
            return 1

        selected_clips = []
        if cli.get("vod_url"):
            source = "scan_vod_url"
            status, selected_clips, reason = step_vod_url(cli["vod_url"])
            set_step_result(results, "source_step", status, reason=reason, selected_count=len(selected_clips), selected_files=[p.name for p in selected_clips])
        elif cli.get("source") == "existing_raw":
            source = "existing_raw_clips"
            status, selected_clips, reason = step_use_existing_raw()
            set_step_result(results, "source_step", status, reason=reason, selected_count=len(selected_clips))
        else:
            choice = source_menu()
            if choice == "0":
                print("Goodbye.")
                log_event("User exited from source menu")
                return 0
            elif choice == "1":
                source = "fetch_twitch_clips"
                status, selected_clips, reason = step_fetch()
                set_step_result(results, "source_step", status, reason=reason, selected_count=len(selected_clips))
            elif choice == "2":
                source = "scan_vod_url"
                status, selected_clips, reason = step_scan_vod()
                set_step_result(results, "source_step", status, reason=reason, selected_count=len(selected_clips), selected_files=[p.name for p in selected_clips])
            elif choice == "3":
                source = "existing_raw_clips"
                status, selected_clips, reason = step_use_existing_raw()
                set_step_result(results, "source_step", status, reason=reason, selected_count=len(selected_clips))
            else:
                print("Invalid option.")
                log_event(f"Invalid source menu option: {choice!r}", echo=True)
                set_step_result(results, "source_step", "FAILED", reason=f"invalid menu option: {choice!r}")
                return 1

        if results["source_step"] != "SUCCESS":
            print_summary(results, source=source)
            return 1 if results["source_step"] == "FAILED" else 0

        proc_status = process_selected_clips(selected_clips, source=source)
        if proc_status == "SUCCESS":
            set_step_result(results, "processing", "SUCCESS", selected_count=len(selected_clips))
        elif proc_status == "SKIPPED":
            set_step_result(results, "processing", "SKIPPED", reason="user skipped or no selected clips")
        else:
            set_step_result(results, "processing", "FAILED", reason="process.py failed or selected clips invalid")
            print_summary(results, source=source)
            return 1

        ready_videos = list_mp4(READY_DIR)
        if ready_videos:
            hook_result = step_hooks()
            hook_status = hook_result.get("status", "SKIPPED")
            reason = hook_result.get("reason")
            if not reason and hook_result.get("failures"):
                reason = f"{len(hook_result['failures'])} hook failure(s)"
            set_step_result(results, "hooks", hook_status, reason=reason, hooked=hook_result.get("hooked", 0), failed=hook_result.get("failed", 0), failures=hook_result.get("failures", []))
        else:
            banner("STEP 3 - ADD HOOK (OPTIONAL)")
            print("No ready videos found, so hook/upload steps are not available.")
            set_step_result(results, "hooks", "SKIPPED", reason="no ready videos")

        final_or_ready = list_mp4(READY_DIR) + list_mp4(FINAL_DIR)
        if final_or_ready:
            upload_result = step_youtube_upload()
            set_step_result(results, "upload", upload_result.get("status", "SKIPPED"), reason=upload_result.get("reason"), file=upload_result.get("file"))
        else:
            set_step_result(results, "upload", "SKIPPED", reason="no ready/final videos")

        print_summary(results, source=source)
        return 1 if any(v == "FAILED" for k, v in results.items() if not k.startswith("_")) else 0
    finally:
        log_event(f"Roman finished (source={source}, results={{{', '.join(f'{k}:{v}' for k,v in results.items() if not k.startswith('_'))}}})")
        try:
            write_run_record(results, source)
        except Exception as e:
            log_event(f"Failed to write workflow run record: {e}", echo=True)
        release_lock()

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("\nInterrupted.")
        release_lock()
        raise SystemExit(130)
    except Exception:
        traceback.print_exc()
        try:
            release_lock()
        except Exception:
            pass
        raise SystemExit(1)
