import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import runtime


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        patch = mock.patch.dict(os.environ, {"PATH": str(self.tmp / "empty"), "LOCALAPPDATA": str(self.tmp / "local")})
        patch.start()
        self.addCleanup(patch.stop)

    def tools(self, folder, *names):
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            (folder / name).write_bytes(b"x")
        return str(folder)

    def test_ffmpeg_is_found_outside_path_only_when_complete(self):
        with mock.patch.object(runtime, "BASE_DIR", self.tmp), mock.patch.object(runtime, "_registry_path", return_value=[]):
            self.assertFalse(runtime.add_ffmpeg_to_path())
            self.tools(self.tmp / "bin", "ffmpeg.exe")
            self.assertFalse(runtime.add_ffmpeg_to_path())
            folder = self.tools(self.tmp / "bin", "ffprobe.exe")
            self.assertTrue(runtime.add_ffmpeg_to_path())
            self.assertTrue(os.environ["PATH"].startswith(folder))

    def test_ffmpeg_on_path_is_left_alone(self):
        folder = self.tools(self.tmp / "tools", "ffmpeg.exe", "ffprobe.exe")
        os.environ["PATH"] = folder
        self.assertTrue(runtime.add_ffmpeg_to_path())
        self.assertEqual(os.environ["PATH"], folder)

    def test_model_folder_falls_back_without_the_preferred_drive(self):
        with mock.patch.object(runtime, "PREFERRED_WHISPER_HOME", self.tmp / "d"):
            self.assertEqual(runtime.whisper_home(), self.tmp / "d")
        blocked = self.tmp / "file"
        blocked.write_bytes(b"")
        with mock.patch.object(runtime, "PREFERRED_WHISPER_HOME", blocked / "whisper"):
            self.assertEqual(runtime.whisper_home(), self.tmp / "local" / "Roman" / "whisper")

    def test_missing_speech_runtime_is_reported(self):
        with mock.patch.object(runtime.ctypes, "CDLL", side_effect=OSError):
            self.assertFalse(runtime.speech_runtime_ready())


if __name__ == "__main__":
    unittest.main()
