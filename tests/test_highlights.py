#!/usr/bin/env python3
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
for p in (str(SCRIPTS_DIR), str(ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import highlights  # noqa: E402
import fetch  # noqa: E402
import process  # noqa: E402


class SpikeDetectionTests(unittest.TestCase):
    def test_flat_series_no_spike(self):
        msgs = [{"offset_seconds": i * 10.0, "username": "u1", "message": "hi"} for i in range(100)]
        spikes = highlights.score_chat_windows(msgs, 1000.0)
        self.assertEqual(spikes, [])

    def test_clear_spike_detected(self):
        msgs = []
        for i in range(20):
            for j in range(5):
                msgs.append({"offset_seconds": i * 10.0 + j, "username": f"u{i}", "message": "ok"})
        for j in range(40):
            msgs.append({"offset_seconds": 250.0 + j * 0.25, "username": f"spike_user_{j}", "message": "pog"})
        spikes = highlights.score_chat_windows(msgs, 300.0)
        self.assertTrue(spikes)
        peak = max(spikes, key=lambda x: x["score"])
        self.assertGreaterEqual(peak["start"], 240.0)
        self.assertLessEqual(peak["end"], 270.0)


class SentenceSnapTests(unittest.TestCase):
    def test_snap_respects_bounds(self):
        segments = [
            {"start": 0.0, "end": 5.0, "text": "Hello there."},
            {"start": 5.0, "end": 10.0, "text": "This is a test."},
            {"start": 10.0, "end": 20.0, "text": "Another sentence here."},
            {"start": 20.0, "end": 35.0, "text": "More talking goes on."},
            {"start": 35.0, "end": 50.0, "text": "Final words now."},
        ]
        start, end = highlights.snap_to_sentences(12.0, 33.0, segments)
        self.assertGreaterEqual(start, 0.0)
        self.assertLessEqual(end, 50.0)
        self.assertLessEqual(end - start, highlights.CLIP_MAX_SECONDS)
        self.assertGreaterEqual(end - start, highlights.CLIP_MIN_SECONDS)
        bounds = {0.0, 5.0, 10.0, 20.0, 35.0, 50.0}
        self.assertIn(start, bounds)
        self.assertIn(end, bounds)

    def test_snap_without_segments_returns_original(self):
        start, end = highlights.snap_to_sentences(10.0, 40.0, [])
        self.assertEqual((start, end), (10.0, 40.0))


class LayoutTests(unittest.TestCase):
    def test_blurred_fill_filter_complex(self):
        cmd = process.build_ffmpeg_command(
            "ffmpeg", "in.mp4", "sub.ass", "out.mp4", "libx264", 64, True,
            config={"layout": "blurred_fill", "subtitle_margin_v": 680},
        )
        joined = " ".join(cmd)
        self.assertIn("-filter_complex", cmd)
        self.assertNotIn("-vf", cmd)
        self.assertIn("gblur=sigma=20", joined)
        self.assertIn("overlay=(W-w)/2:(H-h)/2", joined)
        self.assertIn("subtitles=sub.ass", joined)

    def test_center_crop_uses_vf(self):
        cmd = process.build_ffmpeg_command(
            "ffmpeg", "in.mp4", "sub.ass", "out.mp4", "libx264", 64, True,
            config={"layout": "center_crop"},
        )
        joined = " ".join(cmd)
        self.assertIn("-vf", cmd)
        self.assertNotIn("-filter_complex", cmd)
        self.assertNotIn("gblur", joined)
        self.assertIn("crop=1080:1920", joined)


class FetchSegmentTests(unittest.TestCase):
    def test_build_segment_download_command(self):
        cmd = fetch.build_segment_download_command(
            Path("D:/tmp/out.mp4"), "https://www.twitch.tv/videos/123", [(10.0, 40.0), (70.0, 95.0)]
        )
        joined = " ".join(cmd)
        self.assertIn("--download-sections", cmd)
        self.assertIn("*10.000-40.000,*70.000-95.000", joined)
        self.assertIn("--force-keyframes-at-cuts", cmd)
        self.assertIn("--write-info-json", cmd)

    def test_vod_without_sections_refuses_full_download(self):
        with mock.patch.object(fetch, "_ffmpeg_on_path", return_value=True), \
             mock.patch.object(fetch.subprocess, "run") as run_mock:
            path, err = fetch.download_vod_segments("https://www.twitch.tv/videos/123", [], "clip1")
        self.assertIsNone(path)
        self.assertIn("refusing full vod", (err or "").lower())
        run_mock.assert_not_called()


class CandidatesOutputTests(unittest.TestCase):
    def test_writes_candidates_json(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "candidates.json"
            with mock.patch.object(highlights, "CANDIDATES_FILE", out), \
                 mock.patch.object(highlights, "fetch_chat_messages", return_value=([], "src")), \
                 mock.patch.object(highlights, "_is_url", return_value=False):
                res = highlights.find_candidates("source")
            self.assertEqual(res, [])
            self.assertTrue(out.exists())
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["candidates"], [])


class ConfigTests(unittest.TestCase):
    def test_config_has_layout_and_margin(self):
        cfg = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg.get("layout"), "blurred_fill")
        self.assertEqual(cfg.get("subtitle_margin_v"), 680)


if __name__ == "__main__":
    unittest.main()
