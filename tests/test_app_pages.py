import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import gui_web, posting

GUI = Path(__file__).resolve().parent.parent / "gui"


class ActivityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.folders = {name: self.dir / "videos" / name for name in ("raw", "cut", "ready", "final")}
        for folder in self.folders.values():
            folder.mkdir(parents=True)
        self.state = {"processed": {}}
        for module, name, value in (
            (gui_web, "BASE_DIR", self.dir), (gui_web, "RAW_DIR", self.folders["raw"]), (gui_web, "CUT_DIR", self.folders["cut"]),
            (gui_web, "READY_DIR", self.folders["ready"]), (gui_web, "FINAL_DIR", self.folders["final"]),
            (gui_web, "load_state", lambda: self.state), (posting, "POSTS_DIR", self.dir / "posts"),
            (gui_web.montages, "MONTAGE_DIR", self.dir / "montages"),
        ):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_names_are_readable(self):
        posting.save_source("vod_abc-1_x_157-3725", {"title": "Big talk"})
        self.assertEqual(gui_web._clip_label("vod_abc-1_x_157-3725"), "Big talk (2:37 – 1:02:05)")
        self.assertEqual(gui_web._clip_label("FunnyRedCat-a1B2"), "Funny Red Cat")
        self.assertEqual(gui_web._clip_label("my-trip-2"), "my-trip-2")

    def test_activity_is_newest_first_and_explains_problems(self):
        self.state["processed"] = {
            "a": {"downloaded_at": "2026-12-01T10:00:00Z", "cut_at": "2026-12-01T10:05:00Z", "processed_at": "2026-12-01T10:09:00Z", "preview_applied_at": "2026-12-01T10:09:00Z"},
            "b": {"status": "failed", "error": "ERROR: This clip is no longer available", "failed_at": "2026-12-02T00:00:00Z"},
            "c": {"status": "failed", "error": "quality_gate:too_little_speech_words:1", "failed_at": "2026-12-03T00:00:00Z", "processed_at": "2026-11-01T00:00:00Z"},
        }
        (self.folders["final"] / "a.mp4").write_bytes(b"x")
        with mock.patch.object(posting, "datetime") as clock:
            clock.now.return_value.strftime.return_value = "2026-12-04T00:00:00Z"
            posting.add_post("a", "TikTok")
        events = gui_web._recent_activity()
        self.assertEqual([(e["kind"], e["title"]) for e in events], [("posted", "a"), ("failed", "c"), ("failed", "b"), ("finished", "a"), ("cut", "a"), ("saved", "a"), ("ready", "c")])
        self.assertEqual([e.get("problem") for e in events[1:3]], ["no_speech", "gone"])
        self.assertEqual(gui_web._problem({"status": "failed", "error": "HTTP Error 403: Forbidden"}), "internet")

    def test_a_failed_video_says_so_until_it_has_a_result(self):
        self.state["processed"] = {"c": {"status": "failed", "error": "quality_gate:x"}}
        (self.folders["raw"] / "c.mp4").write_bytes(b"x")
        row = gui_web._raw_rows()[0]
        self.assertEqual((row["status"], row["problem"]), ("FAILED", "no_speech"))
        (self.folders["ready"] / "c.mp4").write_bytes(b"x")
        row = gui_web._raw_rows()[0]
        self.assertEqual((row["status"], row["problem"]), ("READY", ""))


class LanguageTests(unittest.TestCase):
    def test_both_languages_have_the_same_texts_and_placeholders(self):
        for name, least in {"app.js": 50, "preview.js": 50, "montage.js": 30, "montage-timeline.js": 20, "audio.js": 50, "clip-editor.js": 10}.items():
            source = (GUI / name).read_text(encoding="utf-8")
            block = source[source.index("const i18n = {"):]
            english, indonesian = block[:block.index("\n    id: {")], block[block.index("\n    id: {"):block.index("\n  };")]
            texts = [dict(re.findall(r"^      '([^']+)': '((?:[^'\\]|\\.)*)',$", part, re.M)) for part in (english, indonesian)]
            self.assertGreater(len(texts[0]), least, name)
            self.assertEqual(set(texts[0]), set(texts[1]), name)
            for key, text in texts[0].items():
                self.assertEqual(set(re.findall(r"\{\w+\}", text)), set(re.findall(r"\{\w+\}", texts[1][key])), key)

    def test_every_fixed_text_key_exists(self):
        for name in ("app.js", "montage.js", "montage-timeline.js", "audio.js", "clip-editor.js"):
            source = (GUI / name).read_text(encoding="utf-8")
            keys = set(re.findall(r"^      '([^']+)':", source, re.M))
            used = re.findall(r"\bt\('([\w.]+)'", source) + re.findall(r'data-text="([\w.]+)"', source)
            self.assertEqual({key for key in used if key not in keys}, set(), name)


if __name__ == "__main__":
    unittest.main()
