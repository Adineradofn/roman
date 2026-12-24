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

    def test_read_cut_needs_video_and_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "a.mp4").write_bytes(b"x")
            self.assertIsNone(look.read_cut(tmp, "a"))
            (Path(tmp) / "a.json").write_text(json.dumps({"bursts": []}), encoding="utf-8")
            self.assertEqual(look.read_cut(tmp, "a"), {"bursts": []})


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
