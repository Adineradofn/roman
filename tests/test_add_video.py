import io
import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from scripts import add_video, fetch, moments, posting


class AddVideoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.inbox = self.dir / "inbox"
        self.inbox.mkdir()
        (self.dir / "data").mkdir()
        self.raw = self.dir / "videos" / "raw"
        self.raw.mkdir(parents=True)
        for module, name, value in (
            (fetch, "BASE_DIR", self.dir),
            (fetch, "VIDEOS_DIR", self.dir / "videos"),
            (fetch, "RAW_DIR", self.raw),
            (fetch, "STATE_FILE", self.dir / "data" / "state.json"),
            (posting, "POSTS_DIR", self.dir / "data" / "posts"),
            (add_video, "MOMENTS_DIR", self.dir / "data" / "moments"),
        ):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def make(self, name, *options, seconds=1):
        path = self.inbox / name
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=160x90:r=10:d={seconds}",
             "-f", "lavfi", "-i", f"sine=d={seconds}", *options, str(path)],
            check=True,
        )
        return path

    def run_all(self, items, kind):
        output = io.StringIO()
        with redirect_stdout(output):
            add_video.add_all([str(item) for item in items], kind)
        lines = [line for line in output.getvalue().splitlines() if line.startswith(add_video.RESULT_PREFIX)]
        return [json.loads(line[len(add_video.RESULT_PREFIX):]) for line in lines]

    def test_ids_are_safe_and_never_reused(self):
        self.assertEqual(add_video.safe_id("My Holiday_Video (1) é!"), "My-Holiday-Video-1-e")
        self.assertEqual(add_video.safe_id("日本"), "video")
        self.assertEqual(add_video.safe_id("CON"), "video-CON")
        (self.raw / "trip.mp4").touch()
        posting.save_local_source("Trip-2", "old")
        used = add_video.used_ids({"processed": {"trip-3": {}}})
        self.assertEqual(add_video.unique_id("trip", used), "trip-4")

    def test_links_are_recognised(self):
        self.assertEqual(add_video.link_id("clips.twitch.tv/Abc-1?x=1"), ("Abc-1", "https://clips.twitch.tv/Abc-1", False))
        self.assertEqual(add_video.link_id("https://www.twitch.tv/videos/123")[0], "vod_123")
        youtube = ("vod_dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", True)
        for link in ("https://youtu.be/dQw4w9WgXcQ?si=a", "youtube.com/watch?list=PL1&v=dQw4w9WgXcQ&t=9s", "https://www.youtube.com/shorts/dQw4w9WgXcQ"):
            self.assertEqual(add_video.link_id(link), youtube)
        self.assertIsNone(add_video.link_id("https://example.com/video"))

    def test_a_downloaded_link_keeps_earlier_work(self):
        fetch.save_state({"processed": {"Abc": {"final_file": "videos/final/Abc.mp4", "status": "failed", "error": "x"}}})

        def download(clip_id, url):
            path = self.raw / f"{clip_id}.mp4"
            path.write_bytes(b"x")
            return path, None

        link = "https://clips.twitch.tv/Abc"
        with mock.patch.object(fetch, "download_clip", side_effect=download):
            results = self.run_all([link, link, "nope"], "links")
        self.assertEqual([r["status"] for r in results], ["added", "duplicate", "failed"])
        self.assertEqual(results[2]["reason"], "unsupported")
        entry = fetch.load_state()["processed"]["Abc"]
        self.assertEqual(entry["final_file"], "videos/final/Abc.mp4")
        self.assertNotIn("error", entry)

    def test_long_videos_offer_moments_and_save_the_chosen_ones(self):
        info = {
            "title": "Big stream", "channel": "Ado", "duration": 7200.0, "sound_mb": 200, "replays": [],
            "chapters": [{"title": "Just Chatting", "start": 0}, {"title": "Video Games", "start": 3000}],
        }
        found = [{"start": 3600, "end": 3635, "score": 1.0}]
        link = "https://www.twitch.tv/videos/123"
        with mock.patch.object(moments, "lookup", return_value=info), mock.patch.object(moments, "find_moments", return_value=found) as find:
            self.assertEqual(self.run_all([link], "links")[0]["status"], "choose")
            find.assert_not_called()
            self.assertIsNone(add_video.read_moments("vod_123")["moments"])
            self.assertEqual(self.run_all(["vod_123"], "scan")[0]["status"], "choose")
            self.assertEqual(add_video.read_moments("vod_123")["moments"], found)

        def download(url, start, end, target):
            if start == 1:
                return "HTTP Error 403"
            target.write_bytes(b"x")

        with mock.patch.object(fetch, "download_section", side_effect=download):
            results = self.run_all(["vod_123 3600 3635", "vod_123 1 9", "vod_123 3600 3635"], "cut")
        self.assertEqual([r["status"] for r in results], ["added", "failed", "duplicate"])
        self.assertTrue((self.raw / "vod_123_3600-3635.mp4").is_file())
        title, description = posting.suggested_text(posting.read_record("vod_123_3600-3635"))
        self.assertEqual(title, "Big stream")
        self.assertIn("#ado #videogames #twitchclips", description)
        with self.assertRaises(ValueError):
            add_video.moments_file("../state")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_files_become_mp4_and_the_original_is_kept(self):
        mp4 = self.make("My clip.mp4", "-pix_fmt", "yuv420p")
        mov = self.make("My clip.mov", "-c:v", "libx264", "-c:a", "pcm_s16le")
        wmv = self.make("old 日本.wmv")
        before = {path: path.read_bytes() for path in (mp4, mov, wmv)}
        results = self.run_all([mp4, mov, wmv, mp4], "files")
        self.assertEqual([r["status"] for r in results], ["added", "added", "added", "duplicate"])
        self.assertEqual(sorted(p.name for p in self.raw.iterdir()), ["My-clip-2.mp4", "My-clip.mp4", "old.mp4"])
        for path in self.raw.iterdir():
            has_video, seconds = add_video.probe(path)
            self.assertTrue(has_video)
            self.assertAlmostEqual(seconds, 1, delta=0.3)
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        self.assertEqual(posting.suggested_text(posting.read_record("My-clip")), ("My clip", ""))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_other_formats_can_be_added(self):
        yuv = ("-pix_fmt", "yuv420p")
        made = [
            self.make("a.mkv", "-c:v", "libx264", "-c:a", "flac"),
            self.make("b.webm", "-c:v", "libvpx", "-c:a", "libvorbis"),
            self.make("c.avi", "-c:v", "mpeg4", "-c:a", "libmp3lame"),
            self.make("d.mov", "-c:v", "prores_ks", "-c:a", "pcm_s24le"),
            self.make("e.flv", "-c:v", "flv", "-ar", "44100"),
            self.make("f.ts", "-c:v", "libx264", *yuv, "-c:a", "ac3"),
            self.make("g.mpg", "-r", "25", "-c:v", "mpeg2video", "-c:a", "mp2"),
            self.make("h.ogv", "-c:v", "libtheora", *yuv, "-c:a", "libvorbis"),
            self.make("i.gif", "-an"),
            self.make("j.f4v", "-c:v", "libx264", *yuv, "-f", "mp4"),
        ]
        self.assertTrue(all(path.suffix in add_video.VIDEO_EXTENSIONS for path in made))
        self.assertEqual({r["status"] for r in self.run_all(made, "files")}, {"added"})
        for path in made:
            has_video, seconds = add_video.probe(self.raw / f"{path.stem}.mp4")
            self.assertTrue(has_video, path.name)
            self.assertAlmostEqual(seconds, 1, delta=0.3, msg=path.name)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
    def test_bad_files_are_refused_and_leave_nothing(self):
        photo = self.inbox / "photo.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=64x64", "-frames:v", "1", "-update", "1", str(photo)], check=True)
        text = self.inbox / "fake.mp4"
        text.write_text("not a video")
        sound = self.inbox / "song.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", str(sound)], check=True)
        results = self.run_all([photo, text, sound, self.inbox / "gone.mov"], "files")
        self.assertEqual([r["reason"] for r in results], ["no_video", "no_video", "no_video", "missing"])
        self.assertEqual(list(self.raw.iterdir()), [])
        self.assertEqual(fetch.load_state()["processed"], {})


if __name__ == "__main__":
    unittest.main()
