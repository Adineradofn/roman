import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import finish, gui_web


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cut, self.final = self.tmp / "videos" / "cut", self.tmp / "videos" / "final"
        for folder in (self.cut, self.final, self.tmp / "config"):
            folder.mkdir(parents=True)
        self.state, self.records, self.rendered = {}, {}, []
        for name, value in {
            "BASE_DIR": self.tmp, "CUT_DIR": self.cut, "FINAL_DIR": self.final, "CONFIG_FILE": self.tmp / "config" / "config.json",
            "load_state": lambda: self.state, "save_state": self.state.update, "log": lambda text: None,
        }.items():
            self.patch(finish, name, value)
        self.patch(finish.posting, "update_record", lambda clip_id, change: change(self.records.setdefault(clip_id, {})))
        self.patch(finish.look, "render_look", self.render)

    def patch(self, target, name, value):
        patch = mock.patch.object(target, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def render(self, source, captions, output, **settings):
        if source.stem == "broken":
            return False, "no output"
        output.write_text(source.stem, encoding="utf-8")
        self.rendered.append((output.name, [c["text"] for c in captions], settings))
        return True, ""

    def clip(self, name, **data):
        (self.cut / f"{name}.mp4").write_bytes(b"x")
        burst = {"start": 0, "end": 2, "text": f"words of {name}"}
        (self.cut / f"{name}.json").write_text(json.dumps({"bursts": [burst], "duration": 3, "created_at": "v", **data}), encoding="utf-8")

    def make(self, *names):
        listing = self.tmp / "list.txt"
        listing.write_text("\n".join(names), encoding="utf-8")
        printed = []
        with mock.patch("builtins.print", side_effect=lambda text, **_: printed.append(text)):
            code = finish.main([str(listing)])
        return code, printed

    def test_every_clip_keeps_its_own_text_and_a_failure_does_not_stop_the_rest(self):
        self.clip("a", hook={"text": "Look"}, captions=[{"start": 0, "end": 2, "text": "fixed"}, {"start": 2, "end": 3, "text": "no", "hidden": True}])
        self.clip("broken")
        self.clip("b")
        finish.CONFIG_FILE.write_text(json.dumps({"subtitle_margin_v": 900, "background": "keep", "subtitle_fall_in": "slow"}), encoding="utf-8")
        code, printed = self.make("a", "broken", "b")
        self.assertEqual(code, 1)
        self.assertEqual([line for line in printed if "STEP" in line], ["ROMAN_STEP 1 3", "ROMAN_STEP 2 3", "ROMAN_STEP 3 3"])
        self.assertEqual([json.loads(line[13:])["status"] for line in printed if "RESULT" in line], ["finished", "unfinished", "finished"])
        date = finish.final_files.date_prefix()
        self.assertEqual([(name, texts, s["hook"]["text"], s["margin_v"], s["background"], s["style"]["fall_in"]) for name, texts, s in self.rendered], [
            (f"{date}_a.mp4", ["fixed"], "Look", 900, "keep", "slow"), (f"{date}_b.mp4", ["words of b"], "", 900, "keep", "slow"),
        ])
        self.assertEqual(sorted(self.state["processed"]), ["a", "b"])
        self.assertEqual(self.records["a"], {"hook": "Look"})

    def test_only_videos_made_by_preview_are_replaced(self):
        self.clip("a")
        clips_dir = self.final / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        date = finish.final_files.date_prefix()
        foreign = clips_dir / f"{date}_a.mp4"
        foreign.write_text("not from Preview", encoding="utf-8")
        self.make("a")
        self.make("a")
        self.assertEqual(foreign.read_text(encoding="utf-8"), "not from Preview")
        self.assertEqual(sorted(p.name for p in clips_dir.iterdir()), [f"{date}_a.mp4", f"{date}_a_2.mp4"])

    def test_the_list_says_what_still_has_to_be_made(self):
        for name in ("new", "done", "edited"):
            self.clip(name)
        self.clip("ask", silence={"share": 0.4, "cut": False})
        self.make("done", "edited")
        os.utime(self.cut / "done.json", (1, 1))
        os.utime(self.cut / "edited.json", (4e9, 4e9))
        with mock.patch.object(gui_web, "CUT_DIR", self.cut), mock.patch.object(gui_web, "load_state", lambda: self.state):
            states = {clip["id"]: clip["state"] for clip in gui_web.Api().get_finish_list()["clips"]}
        self.assertEqual(states, {"new": "new", "done": "finished", "edited": "changed", "ask": "silence"})


if __name__ == "__main__":
    unittest.main()
