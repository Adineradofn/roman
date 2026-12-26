import hashlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from scripts import runtime, setup_parts


class Response:
    def __init__(self, body, size=None):
        self.body, self.headers = body, {"Content-Length": str(len(body) if size is None else size)}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        yield self.body


def package():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as file:
        for name in ("ffmpeg.exe", "ffprobe.exe", "ffplay.exe"):
            file.writestr(f"ffmpeg-build/bin/{name}", f"new {name}")
    return data.getvalue()


class SetupPartsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.bin = self.dir / "bin"
        for patch in (mock.patch.object(setup_parts, "RETRY_WAIT", 0), mock.patch("builtins.print")):
            patch.start()
            self.addCleanup(patch.stop)

    def download(self, replies, sha256=None):
        checksum = sha256 or hashlib.sha256(package()).hexdigest()
        with mock.patch("requests.get", side_effect=replies) as get, mock.patch.object(setup_parts, "FFMPEG_SHA256", checksum):
            try:
                setup_parts.download_ffmpeg(self.dir)
            finally:
                self.calls = get.call_count

    def names(self):
        return sorted(path.name for path in self.bin.iterdir())

    def test_ffmpeg_is_downloaded_after_a_failed_try(self):
        self.download([OSError("offline"), Response(package(), size=10**6), Response(package())])
        self.assertEqual(self.calls, 3)
        self.assertEqual(self.names(), ["downloaded-by-roman.txt", "ffmpeg.exe", "ffprobe.exe"])

    def test_a_changed_file_is_refused_and_deleted(self):
        with self.assertRaises(setup_parts.SetupError):
            self.download([Response(package())] * 3, sha256="0" * 64)
        self.assertEqual((self.calls, self.names()), (3, []))

    def test_an_existing_ffmpeg_is_never_replaced(self):
        self.bin.mkdir()
        (self.bin / "ffmpeg.exe").write_text("mine")
        self.download([Response(package())])
        self.assertEqual((self.bin / "ffmpeg.exe").read_text(), "mine")
        self.assertNotIn("ffmpeg.exe\n", (self.bin / "downloaded-by-roman.txt").read_text().splitlines(True))
        self.download([])
        self.assertEqual(self.calls, 0)

    def test_an_unsigned_speech_runtime_is_not_started(self):
        with mock.patch.object(setup_parts, "fetch_file"), mock.patch.object(setup_parts, "signed_by_microsoft", return_value=False), mock.patch.object(setup_parts.subprocess, "run") as run:
            self.assertEqual(setup_parts.main(["speech"]), 1)
            run.assert_not_called()

    def test_a_moved_or_older_venv_is_not_kept(self):
        self.assertFalse(setup_parts.same_python(self.dir))
        config = self.dir / ".venv" / "pyvenv.cfg"
        config.parent.mkdir()
        version = sys.version.split()[0]
        for home, made_with, kept in ((sys.base_prefix, version, True), (sys.base_prefix, "3.12.0", False), (str(self.dir / "gone"), version, False), (str(self.dir), version, False)):
            config.write_text(f"home = {home}\nversion = {made_with}\n", encoding="utf-8")
            self.assertEqual(setup_parts.same_python(self.dir), kept, (home, made_with))

    def test_only_an_installed_roman_asks_for_setup(self):
        with mock.patch.object(runtime, "BASE_DIR", self.dir):
            runtime.ask_for_setup()
            self.assertFalse((self.dir / "setup-unfinished").exists())
            self.assertIn("setup.bat", runtime.ffmpeg_missing_message())
            (self.dir / "unins000.exe").write_bytes(b"")
            runtime.ask_for_setup()
            self.assertTrue((self.dir / "setup-unfinished").exists())
            self.assertNotIn("setup.bat", runtime.ffmpeg_missing_message())


@unittest.skipUnless(os.name == "nt", "Windows only")
class SetupScriptTests(unittest.TestCase):
    """Runs the real setup.bat with a stand-in for .venv and Python."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "Roman & co"
        self.dir.mkdir()
        self.mark = self.dir / "setup-unfinished"
        text = (setup_parts.BASE_DIR / "setup.bat").read_text(encoding="utf-8")
        text = text.replace(r'".venv\Scripts\python.exe"', "call .\\fake.bat").replace("%PYCMD%", "call .\\fake.bat").replace("ping -n 6", "ping -n 1")
        text = text.replace("where winget", "where no-winget-here")
        (self.dir / "setup.bat").write_text(text, encoding="utf-8", newline="\r\n")
        for name in ("scripts", "config", ".venv"):
            (self.dir / name).mkdir()
        (self.dir / "config" / "config.example.json").write_text("{}")

    def setup(self, *rules):
        lines = ["@echo off", "echo %*>>calls.txt", *rules, "exit /b 0"]
        (self.dir / "fake.bat").write_text("\r\n".join(lines) + "\r\n", newline="")
        result = setup_parts.subprocess.run(["cmd", "/d", "/c", r".\setup.bat /auto"], cwd=self.dir, capture_output=True, text=True, timeout=60, stdin=setup_parts.subprocess.DEVNULL)
        calls = self.dir / "calls.txt"
        return result.returncode, calls.read_text() if calls.exists() else ""

    def test_success_leaves_no_mark(self):
        code, calls = self.setup()
        self.assertEqual((code, self.mark.exists()), (0, False), calls)
        self.assertTrue((self.dir / "config" / "config.json").exists())

    def test_packages_are_tried_three_times_and_the_mark_stays(self):
        code, calls = self.setup('if "%3"=="install" if "%4"=="-r" exit /b 1')
        self.assertEqual((code, self.mark.exists()), (1, True))
        self.assertEqual(calls.count("requirements.txt"), 3)

    def test_ffmpeg_is_downloaded_directly_without_winget(self):
        code, calls = self.setup(r'if "%~1 %~2"=="scripts\setup_parts.py ffmpeg" echo x>got.txt', r'if "%~1"=="scripts\runtime.py" if "%~2"=="" if not exist got.txt exit /b 1')
        self.assertEqual((code, self.mark.exists()), (0, False), calls)

    def test_missing_ffmpeg_is_reported(self):
        code, calls = self.setup(r'if "%~1"=="scripts\runtime.py" if "%~2"=="" exit /b 1')
        self.assertEqual((code, self.mark.exists()), (2, True), calls)

    def test_setup_does_not_run_twice_at_once(self):
        holder = setup_parts.subprocess.Popen('cmd /d /c "ping -n 30 127.0.0.1 >nul 9>setup-unfinished"', cwd=self.dir)
        self.addCleanup(holder.wait)
        self.addCleanup(lambda: setup_parts.subprocess.run(["taskkill", "/T", "/F", "/PID", str(holder.pid)], capture_output=True))
        setup_parts.time.sleep(1)
        code, calls = self.setup()
        self.assertEqual((code, calls), (3, ""))


if __name__ == "__main__":
    unittest.main()
