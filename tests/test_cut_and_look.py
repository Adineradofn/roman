import json
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from scripts import process, render_look as look


class SegmentTests(unittest.TestCase):
    def test_trim_segments_maps_joined_time_back_to_source(self):
        kept = process.trim_segments([(0, 2), (5, 9), (20, 21)], 1, 4)
        self.assertEqual(kept, [(1, 2), (5, 8)])

    def test_snap_segments_uses_whole_frames_inside_the_clip(self):
        snapped = process.snap_segments([(0.004, 1.009), (2.0, 9.9)], Fraction(30), 5.0)
        self.assertEqual(snapped, [(0.0, 1.0), (2.0, 5.0)])

    def test_fit_bursts_shifts_and_drops_outside(self):
        bursts = [{"start": 0, "end": 1, "text": "a"}, {"start": 2, "end": 3, "text": "b"}, {"start": 8, "end": 9, "text": "c"}]
        self.assertEqual(process.fit_bursts(bursts, 2, 4), [{"start": 0.0, "end": 1.0, "text": "b"}])


class LookTests(unittest.TestCase):
    def test_background_falls_back_to_layout(self):
        self.assertEqual(look.resolve_background("keep", "center_crop"), "keep")
        self.assertEqual(look.resolve_background("", "center_crop"), "none")
        self.assertEqual(look.resolve_background(None), "blur")

    def test_caption_is_held_into_the_pause_but_not_past_the_next_one(self):
        bursts = [{"start": 1, "end": 1.3, "text": "Jesus."}, {"start": 5, "end": 5.2, "text": "Wait"}, {"start": 7, "end": 9, "text": "over there"}]
        shown = look.readable_bursts(bursts, 10)
        self.assertEqual([(b["start"], b["end"]) for b in shown], [(1.0, 2.2), (5.0, 6.2), (7.0, 9.35)])

    def test_fast_captions_are_joined_without_losing_words(self):
        bursts = [{"start": i * 0.4, "end": i * 0.4 + 0.41, "text": f"one two {i}"} for i in range(10)]
        shown = look.readable_bursts(bursts, 5)
        self.assertEqual(" ".join(b["text"] for b in shown), " ".join(b["text"] for b in bursts))
        self.assertTrue(all(b["end"] - b["start"] >= 1 for b in shown))
        self.assertTrue(all(a["end"] <= b["start"] for a, b in zip(shown, shown[1:])))
        self.assertLessEqual(shown[-1]["end"], 5)

    def test_no_captions_stays_empty(self):
        self.assertEqual(look.readable_bursts([], 5), [])

    def test_read_cut_needs_video_and_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.mp4").write_bytes(b"x")
            self.assertIsNone(look.read_cut(tmp, "a"))
            (Path(tmp) / "a.json").write_text(json.dumps({"bursts": []}), encoding="utf-8")
            self.assertEqual(look.read_cut(tmp, "a"), {"bursts": []})


class CaptionEditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bursts = [{"start": 0, "end": 1, "text": "helo there"}, {"start": 3, "end": 4, "text": "bad line"}, {"start": 6, "end": 7, "text": "last"}]
        (self.tmp / "a.mp4").write_bytes(b"x")
        (self.tmp / "a.json").write_text(json.dumps({"bursts": self.bursts, "duration": 9, "created_at": "v1"}), encoding="utf-8")

    def edit(self, *texts, version="v1", hidden=()):
        return look.save_captions(self.tmp, "a", version, [{"text": t, "hidden": i in hidden} for i, t in enumerate(texts)])

    def test_edits_are_saved_and_the_original_is_kept(self):
        self.edit("héllo {there}", "bad line", " ", hidden={1})
        data = look.read_cut(self.tmp, "a")
        self.assertEqual([c["text"] for c in look.shown_captions(data)], ["héllo (there)"])
        self.assertEqual([c["text"] for c in look.all_captions(data)], ["héllo (there)", "bad line", "last"])
        self.assertEqual(data["bursts"], self.bursts)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["a.json", "a.mp4"])

    def test_hidden_lines_can_be_restored_and_reset(self):
        self.edit("x", "bad line", "last", hidden={0, 1, 2})
        self.assertEqual(look.shown_captions(look.read_cut(self.tmp, "a")), [])
        self.edit("x", "bad line", "last")
        self.assertEqual(len(look.shown_captions(look.read_cut(self.tmp, "a"))), 3)
        look.save_captions(self.tmp, "a", "v1", None)
        self.assertEqual(look.shown_captions(look.read_cut(self.tmp, "a"))[0]["text"], "helo there")

    def test_edits_for_an_older_cut_are_refused(self):
        before = (self.tmp / "a.json").read_bytes()
        for call in (lambda: self.edit("x", "y", "z", version="v0"), lambda: self.edit("x")):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual((self.tmp / "a.json").read_bytes(), before)


    def test_hook_and_caption_edits_do_not_replace_each_other(self):
        look.save_hook(self.tmp, "a", "v1", {"text": " Wait  for it \n\n now ", "top": 5000, "seconds": 2})
        self.edit("x", "bad line", "last")
        data = look.read_cut(self.tmp, "a")
        self.assertEqual(data["hook"], {"text": "Wait for it\nnow", "top": look.HOOK_TOP_MAX, "seconds": 2})
        self.assertEqual(data["captions"][0]["text"], "x")

    def test_bad_hook_values_fall_back(self):
        self.assertEqual(look.clean_hook({"text": None, "top": "x", "seconds": "nan"}), {"text": "", "top": look.HOOK_TOP, "seconds": 0})
        self.assertEqual(look.clean_hook(None, 500, "2.0"), {"text": "", "top": 500, "seconds": 2})


class HookImageTests(unittest.TestCase):
    def test_long_hooks_wrap_inside_the_frame(self):
        one = look.draw_hook("Short", 1080)
        many = look.draw_hook("A very long hook " * 6 + "W" * 60, 1080)
        self.assertGreater(many.height, one.height * 3)
        self.assertLessEqual(many.width, 1080 - 60)
        self.assertIsNone(look.draw_hook("  \n ", 1080))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg not on PATH")
class FfmpegTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.source = self.tmp / "source.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=4",
            "-f", "lavfi", "-i", "sine=d=4", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(self.source),
        ], check=True)

    def test_joined_segments_keep_their_full_length(self):
        output = self.tmp / "cut.part"
        ok = process.write_cut_video("ffmpeg", self.source, [(0, 1.5), (2, 3), (3.5, 4)], Fraction(30), True, output)
        self.assertTrue(ok)
        self.assertAlmostEqual(process.get_media_duration("ffprobe", output), 3.0, delta=0.05)

    def test_every_background_renders_and_cleans_up(self):
        bursts = [{"start": 0, "end": 2, "text": "hello"}]
        for background in look.BACKGROUNDS:
            with self.subTest(background=background):
                output = self.tmp / "out" / f"{background}.mp4"
                ok, error = look.render_look(self.source, bursts, output, background=background, margin_v=680, font_size=42, orientation="vertical")
                self.assertTrue(ok, error)
                size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(output)], capture_output=True, text=True).stdout.strip()
                self.assertEqual(size, "1080,1920")
                self.assertEqual([p.name for p in output.parent.glob("_*")], [])

    def hook_brightness(self, video, at):
        data = subprocess.run([
            "ffmpeg", "-v", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1",
            "-vf", "crop=600:80:240:320", "-pix_fmt", "gray", "-f", "rawvideo", "-",
        ], capture_output=True, check=True).stdout
        return max(data)

    def test_hook_fades_after_its_time_or_stays(self):
        for seconds, late in ((1, False), (0, True)):
            with self.subTest(seconds=seconds):
                output = self.tmp / "out" / f"hook{seconds}.mp4"
                ok, error = look.render_look(
                    self.source, [], output, background="keep", margin_v=680, font_size=42, orientation="vertical",
                    hook={"text": "HOOK TEXT", "top": 320, "seconds": seconds},
                )
                self.assertTrue(ok, error)
                self.assertGreater(self.hook_brightness(output, 0.5), 200)
                self.assertEqual(self.hook_brightness(output, 3) > 200, late)
                self.assertAlmostEqual(process.get_media_duration("ffprobe", output), 4.0, delta=0.1)
                self.assertEqual([p.name for p in output.parent.glob("_*")], [])

    def test_failed_render_keeps_the_existing_video(self):
        output = self.tmp / "ready.mp4"
        output.write_bytes(b"old")
        broken = self.tmp / "broken.mp4"
        broken.write_bytes(b"not a video")
        ok, _ = look.render_look(broken, [], output, background="blur", margin_v=680, font_size=42, orientation="vertical")
        self.assertFalse(ok)
        self.assertEqual(output.read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
