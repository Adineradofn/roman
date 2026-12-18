import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

# Ensure project root importable
ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
for pth in (str(SCRIPTS_DIR), str(ROOT)):
    if pth not in sys.path:
        sys.path.insert(0, pth)

import main  # noqa: E402


class TempProjectMixin:
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.td = Path(self._td.name)
        self.videos = self.td / "videos"
        self.raw = self.videos / "raw"
        self.ready = self.videos / "ready"
        self.final = self.videos / "final"
        self.logs = self.td / "logs"
        self.config = self.td / "config"
        for p in (self.raw, self.ready, self.final, self.logs, self.config):
            p.mkdir(parents=True, exist_ok=True)
        self.state_file = self.td / "state.json"
        self.workflow_file = self.td / "workflow_state.json"
        self.lock_file = self.logs / "roman.lock"

        # Patch module-level paths used by main.
        self._patches = [
            mock.patch.object(main, "BASE_DIR", self.td),
            mock.patch.object(main, "VIDEOS_DIR", self.videos),
            mock.patch.object(main, "RAW_DIR", self.raw),
            mock.patch.object(main, "READY_DIR", self.ready),
            mock.patch.object(main, "FINAL_DIR", self.final),
            mock.patch.object(main, "LOGS_DIR", self.logs),
            mock.patch.object(main, "CONFIG_DIR", self.config),
            mock.patch.object(main, "STATE_FILE", self.state_file),
            mock.patch.object(main, "WORKFLOW_STATE_FILE", self.workflow_file),
            mock.patch.object(main, "LOCK_FILE", self.lock_file),
            mock.patch.object(main, "PIPELINE_LOG", self.logs / "pipeline.log"),
            mock.patch.object(main, "APP_LOG_FILE", self.logs / "pipeline.log"),
            mock.patch.object(main, "log_event", lambda *a, **k: None),
            mock.patch.object(main, "log_section", lambda *a, **k: None),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self._td.cleanup)

    def _write(self, path: Path, data: bytes = b"x"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path


class SourceIsolationTests(TempProjectMixin, unittest.TestCase):
    def test_vod_scan_processes_only_current_run_clips(self):
        old = self._write(self.raw / "old.mp4", b"old")
        new_name = "newcut.mp4"

        def fake_run_script(name, args=None, **kwargs):
            if name == "find_moments":
                # Simulate a cut produced by this run.
                self._write(self.raw / new_name, b"new")
                return {"ok": True, "exit_code": 0, "timed_out": False, "interrupted": False, "error": None, "output": f"Saved: videos/raw/{new_name}\n"}
            if name == "process":
                # During isolation only the new clip should be visible in videos/raw/.
                names = sorted(p.name for p in self.raw.glob("*.mp4"))
                self.assertEqual(names, [new_name])
                return {"ok": True, "exit_code": 0, "timed_out": False, "interrupted": False, "error": None, "output": ""}
            raise AssertionError(f"unexpected script {name}")

        with mock.patch.object(main, "run_script", side_effect=fake_run_script), \
             mock.patch.object(main, "prompt", return_value="https://www.twitch.tv/videos/123"), \
             mock.patch.object(main, "ask_yes_no", return_value=True):
            status, selected, reason = main.step_scan_vod()

        self.assertEqual(status, "SUCCESS")
        self.assertEqual([p.name for p in selected], [new_name])
        # Old file restored/untouched.
        self.assertTrue(old.exists())
        self.assertEqual(old.read_bytes(), b"old")

    def test_vod_scan_zero_clips_does_not_process_old_raw(self):
        old = self._write(self.raw / "old.mp4", b"old")

        def fake_run_script(name, args=None, **kwargs):
            if name == "find_moments":
                return {"ok": True, "exit_code": 0, "timed_out": False, "interrupted": False, "error": None, "output": "no cuts"}
            if name == "process":
                raise AssertionError("process.py must not run when VOD scan produced no clips")
            raise AssertionError(name)

        with mock.patch.object(main, "run_script", side_effect=fake_run_script), \
             mock.patch.object(main, "prompt", return_value="https://www.twitch.tv/videos/123"):
            status, selected, reason = main.step_scan_vod()

        self.assertEqual(status, "NO_NEW_CLIPS")
        self.assertEqual(selected, [])
        self.assertIsNotNone(reason)
        self.assertTrue(old.exists())

    def test_fetch_no_new_clips_does_not_report_success(self):
        old = self._write(self.raw / "old.mp4", b"old")

        def fake_run_script(name, args=None, **kwargs):
            if name == "fetch":
                # no new files created
                return {"ok": True, "exit_code": 0, "timed_out": False, "interrupted": False, "error": None, "output": "No new clips found."}
            raise AssertionError(name)

        with mock.patch.object(main, "run_script", side_effect=fake_run_script):
            status, selected, reason = main.step_fetch()

        self.assertEqual(status, "NO_NEW_CLIPS")
        self.assertIn("no new clips", (reason or "").lower())
        self.assertEqual([p.name for p in selected], ["old.mp4"])
        self.assertTrue(old.exists())


class LockTests(TempProjectMixin, unittest.TestCase):
    def test_two_simultaneous_lock_attempts_second_fails(self):
        my_start = "2026-01-01T00:00:00Z"
        with mock.patch.object(main, "_pid_is_running", return_value=True), \
             mock.patch.object(main, "_windows_process_start_time", return_value=my_start), \
             mock.patch.object(main, "_process_image_name", return_value=r"C:\Python\python.exe"):
            self.assertTrue(main.acquire_lock())
            # Second attempt sees active lock owned by same PID/start.
            self.assertFalse(main.acquire_lock())
            self.assertTrue(self.lock_file.exists())
            main.release_lock()
            self.assertFalse(self.lock_file.exists())

    def test_stale_lock_dead_pid_is_recovered(self):
        stale = {"pid": 999999, "started_at": "2026-01-01T00:00:00Z", "process_start_time": "2026-01-01T00:00:00Z", "app": "roman"}
        self.lock_file.write_text(json.dumps(stale), encoding="utf-8")
        with mock.patch.object(main, "_pid_is_running", return_value=False), \
             mock.patch.object(main, "_windows_process_start_time", return_value="2026-01-01T00:00:00Z"), \
             mock.patch.object(main, "_process_image_name", return_value=None):
            ok = main.acquire_lock()
        self.assertTrue(ok)
        data = json.loads(self.lock_file.read_text(encoding="utf-8"))
        self.assertEqual(data.get("pid"), os.getpid())
        main.release_lock()

    def test_running_pid_with_mismatched_start_time_treated_as_stale(self):
        stale = {"pid": 1234, "started_at": "2026-01-01T00:00:00Z", "process_start_time": "2026-01-01T00:00:00Z", "app": "roman"}
        self.lock_file.write_text(json.dumps(stale), encoding="utf-8")
        def fake_start(pid):
            if pid == 1234:
                return "2026-02-01T00:00:00Z"  # reused PID
            return "2026-01-01T00:00:00Z"
        with mock.patch.object(main, "_pid_is_running", return_value=True), \
             mock.patch.object(main, "_windows_process_start_time", side_effect=fake_start), \
             mock.patch.object(main, "_process_image_name", return_value=r"C:\Windows\System32\notepad.exe"):
            ok = main.acquire_lock()
        self.assertTrue(ok)
        main.release_lock()

    def test_running_pid_unverified_identity_is_not_deleted(self):
        active = {"pid": 4321, "started_at": "2026-01-01T00:00:00Z", "process_start_time": None, "app": "roman"}
        self.lock_file.write_text(json.dumps(stale := active), encoding="utf-8")
        with mock.patch.object(main, "_pid_is_running", return_value=True), \
             mock.patch.object(main, "_windows_process_start_time", return_value=None), \
             mock.patch.object(main, "_process_image_name", return_value=r"C:\Windows\System32\python.exe"):
            ok = main.acquire_lock()
        self.assertFalse(ok)
        # original lock preserved
        self.assertEqual(json.loads(self.lock_file.read_text(encoding="utf-8"))["pid"], 4321)


class SubprocessTests(TempProjectMixin, unittest.TestCase):
    def test_run_script_handles_large_and_non_utf8_output(self):
        # Fake process stdout as bytes including invalid UTF-8 and many lines.
        class FakeStdout:
            def __init__(self):
                self._chunks = [b"hello\n", b"\xff\xfe bad utf8\n"] + [b"line %d\n" % i for i in range(500)]
                self._i = 0
            def read(self, n):
                if self._i >= len(self._chunks):
                    return b""
                c = self._chunks[self._i]
                self._i += 1
                return c
        class FakeProc:
            def __init__(self):
                self.stdout = FakeStdout()
                self.returncode = 0
            def wait(self, timeout=None):
                return 0
        with mock.patch.object(main.subprocess, "Popen", return_value=FakeProc()):
            buf = io.StringIO()
            with redirect_stdout(buf):
                result = main.run_script("fetch", [], timeout=5)
        self.assertTrue(result["ok"])
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("hello", result["output"])
        self.assertIn("bad utf8", result["output"])
        # Captured output should contain many lines (not deadlocked)
        self.assertIn("line 499", result["output"])

    def test_run_script_timeout(self):
        class FakeStdout:
            def read(self, n):
                return b""
        class FakeProc:
            def __init__(self):
                self.stdout = FakeStdout()
                self.returncode = None
                self.terminated = False
                self.killed = False
            def wait(self, timeout=None):
                if timeout is not None and not self.terminated and not self.killed:
                    raise subprocess.TimeoutExpired(cmd="x", timeout=timeout)
                self.returncode = -9 if self.killed else -15
                return self.returncode
            def terminate(self):
                self.terminated = True
            def kill(self):
                self.killed = True
        with mock.patch.object(main.subprocess, "Popen", return_value=FakeProc()):
            result = main.run_script("fetch", [], timeout=0.01)
        self.assertFalse(result["ok"])
        self.assertTrue(result["timed_out"])
        self.assertIn("timeout", (result.get("error") or ""))


class WorkflowStateTests(TempProjectMixin, unittest.TestCase):
    def test_corrupted_workflow_state_is_not_silently_reset(self):
        self.workflow_file.write_text("{not json", encoding="utf-8")
        data = main.load_workflow_state()
        self.assertIn("clips", data)
        self.assertIn("runs", data)
        # corrupted file preserved as backup
        backups = list(self.td.glob("workflow_state.corrupt-*.json"))
        self.assertTrue(backups)

    def test_run_record_persists_failures(self):
        results = {
            "_started_at": "2026-01-01T00:00:00Z",
            "source_step": "SUCCESS",
            "processing": "FAILED",
            "hooks": "SKIPPED",
            "upload": "SKIPPED",
            "step_details": {
                "source_step": {"status": "SUCCESS", "updated_at": "2026-01-01T00:00:00Z"},
                "processing": {"status": "FAILED", "reason": "process.py failed", "updated_at": "2026-01-01T00:00:00Z"},
            },
            "failures": [{"step": "processing", "reason": "process.py failed", "at": "2026-01-01T00:00:00Z"}],
        }
        main.write_run_record(results, "existing_raw_clips")
        data = json.loads(self.workflow_file.read_text(encoding="utf-8"))
        self.assertEqual(len(data["runs"]), 1)
        run = data["runs"][0]
        self.assertEqual(run["results"]["processing"], "FAILED")
        self.assertEqual(run["results"]["failures"][0]["step"], "processing")

    def test_hook_failure_is_recorded_and_not_marked_skipped(self):
        self._write(self.ready / "clip1.mp4", b"video")
        prompts = iter(["1", "BAD HOOK", "2"])  # select clip, hook text, finish
        with mock.patch.object(main, "prompt", side_effect=lambda *_: next(prompts)), \
             mock.patch.object(main, "ask_yes_no", side_effect=[True, False]), \
             mock.patch.object(main, "run_script", return_value={"ok": False, "exit_code": 2, "timed_out": False, "interrupted": False, "error": None, "output": "boom"}):
            out = io.StringIO()
            with redirect_stdout(out):
                result = main.step_hooks()
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["failed"], 1)
        wf = json.loads(self.workflow_file.read_text(encoding="utf-8"))
        self.assertEqual(wf["clips"]["clip1"]["hook_status"], "failed")


class UploadTests(TempProjectMixin, unittest.TestCase):
    def test_upload_duplicate_detection_and_no_record_warning(self):
        clip = self._write(self.ready / "clip1.mp4", b"video")
        state = {"processed": {"clip1": {"ready_file": "videos/ready/clip1.mp4", "uploaded_at": "2026-01-01T00:00:00Z", "youtube_video_id": "abc"}}}
        entry = main.upload_state_for_path(clip, state)
        self.assertTrue(main.is_uploaded_entry(entry))
        self.assertIn("local-state-record", main.upload_record_source(entry))

        clip2 = self._write(self.ready / "clip2.mp4", b"video2")
        self.assertFalse(main.is_uploaded_entry(main.upload_state_for_path(clip2, state)))
        self.assertEqual(main.upload_record_source(None), "no-local-upload-record")


if __name__ == "__main__":
    unittest.main()
