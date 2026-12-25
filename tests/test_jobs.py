import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from scripts import add_video, fetch, gui_web

CHILD = "import sys, time; open(sys.argv[1], 'w').close(); time.sleep(60)"
PARENT = f"import subprocess, sys; print('ROMAN_STEP 2 3', flush=True); subprocess.run([sys.executable, '-c', {CHILD!r}, sys.argv[1]])"


def wait_for(check, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.05)
    return False


class RunToolTests(unittest.TestCase):
    def test_the_time_limit_also_stops_programs_started_by_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            started = time.time()
            with self.assertRaises(subprocess.TimeoutExpired):
                fetch.run_tool([sys.executable, "-c", PARENT, str(Path(folder) / "up")], 3)
            self.assertLess(time.time() - started, 9)

    def test_output_and_the_real_reason_are_returned(self):
        code, lines = fetch.run_tool([sys.executable, "-c", "print('ERROR: blocked'); print('bye'); raise SystemExit(3)"], 20)
        self.assertEqual(code, 3)
        self.assertEqual(fetch.failure_reason(lines, ""), "ERROR: blocked")
        self.assertEqual(fetch.failure_reason([], "none"), "none")

    def test_the_slow_format_is_only_the_last_try(self):
        used = []

        def run(command, timeout):
            used.append(command[command.index("-S") + 1])
            return 1, ["ERROR: refused"]

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(fetch, "BASE_DIR", Path(folder)), \
             mock.patch.object(fetch, "_ffmpeg_on_path", return_value=True), mock.patch.object(fetch, "run_tool", side_effect=run), mock.patch.object(fetch, "log"):
            self.assertEqual(fetch.download_section("https://youtu.be/x", 1, 9, Path(folder) / "a.mp4"), "ERROR: refused")
            self.assertEqual(list((Path(folder) / "data").iterdir()), [])
        self.assertEqual(used, [fetch.FAST_FORMATS] * 3 + [fetch.BACKUP_FORMATS])


class JobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.raw, self.cut = self.dir / "raw", self.dir / "cut"
        for folder in (self.raw, self.cut, self.dir / "data"):
            folder.mkdir()
        for module, name, value in (
            (gui_web, "BASE_DIR", self.dir), (gui_web, "PY", Path(sys.executable)), (gui_web, "RAW_DIR", self.raw),
            (gui_web, "CUT_DIR", self.cut), (gui_web, "PIPELINE_LOG", self.dir / "logs" / "pipeline.log"),
            (add_video.moments, "SCAN_DIR", self.dir / "data" / "scan"),
        ):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.api = gui_web.Api()
        self.addCleanup(self.api.shutdown)

    def test_stop_ends_everything_and_removes_only_its_own_leftovers(self):
        (self.raw / "older.part").write_bytes(b"x")
        time.sleep(1.2)
        up = self.dir / "up"
        self.assertTrue(self.api._start_job(["-c", PARENT, str(up)], "Download moments")["ok"])
        self.assertTrue(wait_for(up.exists))
        self.assertEqual(self.api.poll_job()["step"], [2, 3])
        (self.dir / "data" / "part_new").mkdir()
        (self.cut / "_a.part").write_bytes(b"x")
        (self.cut / "a.mp4").write_bytes(b"x")
        self.assertTrue(self.api.stop_job()["ok"])
        self.assertTrue(wait_for(lambda: not self.api.busy, 8))
        done = [event for event in self.api.poll_job()["events"] if event[0] == "done"]
        self.assertTrue(done[0][1]["stopped"])
        self.assertEqual(list((self.dir / "data").iterdir()), [])
        self.assertEqual([p.name for p in self.cut.iterdir()], ["a.mp4"])
        self.assertTrue((self.raw / "older.part").exists())
        self.assertFalse(self.api.stop_job()["ok"])

    def test_a_second_script_runs_after_the_first_and_reaches_the_log(self):
        self.api._start_job(["-c", "print('one')"], "Download moments", then=lambda: ["-c", "print('two')"])
        self.assertTrue(wait_for(lambda: not self.api.busy))
        self.assertEqual(self.api.poll_job()["exit_code"], 0)
        self.assertEqual([line for line in (self.dir / "logs" / "pipeline.log").read_text(encoding="utf-8").splitlines() if line in ("one", "two")], ["one", "two"])

    def test_the_face_of_a_streamer_is_remembered(self):
        with tempfile.TemporaryDirectory() as folder:
            cut = Path(folder)
            for name in ("one", "two", "other"):
                (cut / f"{name}.mp4").write_bytes(b"x")
                (cut / f"{name}.json").write_text(json.dumps({"bursts": [], "created_at": "v"}), encoding="utf-8")
            streamers = {"one": "Kyedae", "two": "kyedae", "other": ""}
            with mock.patch.object(gui_web, "CUT_DIR", cut), mock.patch.object(gui_web.faces, "FACES_FILE", cut / "faces.json"), \
                 mock.patch.dict(gui_web.PREVIEW_FOLDERS, {"cut": cut}), mock.patch.object(gui_web, "_streamer", streamers.get):
                box = [0, 0.1, 0.25, 0.3]
                self.api.save_face("cut/one.mp4", "v", {"on": True, "box": box, "game": 30, "split": 0.6})
                self.assertEqual(self.api.get_preview_data("cut/one.mp4")["face"], {"on": True, "box": box, "game": 30, "split": 0.6})
                self.assertEqual(self.api.get_preview_data("cut/two.mp4")["face"], {"on": False, "box": box, "game": 30, "split": 0.6})
                self.assertIsNone(self.api.get_preview_data("cut/other.mp4")["face"]["box"])

    def test_sizes_and_the_hook_color_are_remembered(self):
        config = self.dir / "config.json"
        with mock.patch.object(gui_web, "CONFIG_FILE", config), mock.patch.object(gui_web.finish, "CONFIG_FILE", config):
            self.assertEqual([gui_web.finish.saved_look()[key] for key in ("font_size", "hook_font_size")], [42, 64])
            self.api._save_look(self.api._look(680, "blur", {"size": 80, "hook_size": 100, "hook_color": "#FCEE0A"}))
            saved = gui_web.finish.saved_look()
            self.assertEqual((saved["font_size"], saved["hook_font_size"], saved["style"]["hook_color"]), (80, 100, "#fcee0a"))

    def test_the_speech_download_is_shown_and_can_be_tried_again(self):
        self.api._push_line("ROMAN_STAGE speech")
        self.api._push_line("ROMAN_PROGRESS 40")
        job = self.api._snapshot_job()
        self.assertEqual((job["stage"], job["progress"]), ("speech", 40))
        self.api._push_line("ROMAN_STAGE")
        self.assertEqual(self.api._snapshot_job()["stage"], "")
        self.api.process_args = ["process.py", "--cut-only", "--file", "a.mp4"]
        with mock.patch.object(self.api, "_start_job", return_value={"ok": True}) as start:
            self.api.retry_process()
        self.assertEqual(start.call_args.args[0], ["process.py", "--cut-only", "--file", "a.mp4"])

    def test_edited_subtitles_are_only_replaced_after_a_warning(self):
        (self.raw / "a.mp4").write_bytes(b"x")
        (self.cut / "a.mp4").write_bytes(b"x")
        settings = {"cut_mode": "silence", "subtitles_in": "english"}
        with mock.patch.object(gui_web, "_load_config_value", side_effect=lambda key, default, allowed=None: settings.get(key, default)), \
             mock.patch.object(self.api, "_start_job", return_value={"ok": True}) as start:
            for edits, language, warned in (({}, "spoken", False), ({"captions": []}, "english", False), ({"captions": []}, "spoken", True)):
                (self.cut / "a.json").write_text(json.dumps({"bursts": [], "cut_mode": "silence", **edits}), encoding="utf-8")
                settings["subtitles_in"] = language
                self.assertEqual(bool(self.api.run_process("a.mp4").get("replaces_edits")), warned)
            self.assertEqual(start.call_count, 2)
            self.api.run_process("a.mp4", True)
            self.assertEqual(start.call_count, 3)

    def test_prepare_cuts_only_the_chosen_moments_that_were_saved(self):
        scripts = self.dir / "scripts"
        scripts.mkdir()
        (scripts / "add_video.py").write_text(
            "import sys, pathlib\nfor line in open(sys.argv[2]):\n    v, a, b = line.split()\n    if a != '50': pathlib.Path('raw', f'{v}_{a}-{b}.mp4').write_bytes(b'x')\n", encoding="utf-8")
        (scripts / "process.py").write_text(
            "import sys, json, pathlib\npathlib.Path('args.json').write_text(json.dumps(sys.argv[1:]))\np = pathlib.Path(sys.argv[3])\n"
            "pathlib.Path('cut', p.name).write_bytes(b'x')\npathlib.Path('cut', p.stem + '.json').write_text('{\"bursts\": []}')\n", encoding="utf-8")
        (self.raw / "other.mp4").write_bytes(b"x")
        with mock.patch.object(gui_web, "SCRIPTS_DIR", scripts), mock.patch.object(add_video, "read_moments", return_value={"duration": 500}):
            self.assertTrue(self.api.download_moments("vod_a", [[1, 30], [50, 90], [100, 130]], True)["ok"])
            self.assertTrue(wait_for(lambda: not self.api.busy))
        used = json.loads((self.dir / "args.json").read_text())
        self.assertEqual([Path(value).name for value in used if value.endswith(".mp4")], ["vod_a_1-30.mp4", "vod_a_100-130.mp4"])
        self.assertEqual([(r["name"], r["status"]) for r in self.api.poll_job()["results"]], [("vod_a_1-30", "prepared"), ("vod_a_100-130", "unprepared")])


@unittest.skipUnless(os.name == "nt", "needs Windows")
class WindowIconTests(unittest.TestCase):
    def test_the_window_keeps_the_roman_icon(self):
        import clr
        clr.AddReference("System.Drawing")
        clr.AddReference("System.Windows.Forms")
        from System import GC
        from System.Drawing import Icon
        from System.Windows.Forms import Form

        def pixels(icon):
            picture = icon.ToBitmap()
            return [picture.GetPixel(x, y).ToArgb() for x in range(0, picture.Width, 4) for y in range(0, picture.Height, 4)]

        form = Form()
        self.addCleanup(form.Dispose)
        roman = pixels(Icon(str(gui_web.ICON_ICO)))
        self.assertNotEqual(pixels(form.Icon), roman)
        gui_web._set_window_icon(mock.Mock(native=form))
        GC.Collect()
        GC.WaitForPendingFinalizers()
        self.assertEqual(pixels(form.Icon), roman)


if __name__ == "__main__":
    unittest.main()
