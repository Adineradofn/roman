import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import final_files, gui_web, montages, posting


class FinalFilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.final = self.tmp / "videos" / "final"
        self.raw = self.tmp / "videos" / "raw"
        self.cut = self.tmp / "videos" / "cut"
        self.posts = self.tmp / "data" / "posts"
        self.montages = self.tmp / "data" / "montages"
        for folder in (self.final, self.raw, self.cut, self.posts, self.montages):
            folder.mkdir(parents=True)
        self.state = {"processed": {}}
        for target, name, value in (
            (montages, "BASE_DIR", self.tmp),
            (montages, "MONTAGE_DIR", self.montages),
            (posting, "POSTS_DIR", self.posts),
        ):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def _sync(self, clip_id, is_posted):
        return final_files.sync_posted_location(
            clip_id, is_posted,
            base_dir=self.tmp, final_dir=self.final,
            load_state_fn=lambda: self.state, save_state_fn=self.state.update,
        )

    def test_slug_and_stems(self):
        self.assertEqual(final_files.slugify("Kids still got it!!"), "kids-still-got-it")
        ts = 1798711200
        date = final_files.date_prefix(ts)
        rec = {"source": {"streamer": "tarik", "title": "Kids still got it"}}
        self.assertEqual(final_files.clip_stem("Abc-1", rec, ts), f"{date}_tarik_kids-still-got-it")
        local = {"source": {"local": True, "title": "My Vlog #1"}}
        self.assertEqual(final_files.clip_stem("my-vlog", local, ts), f"{date}_my-vlog-1")
        self.assertEqual(final_files.montage_stem("montage-1", {"title": "Best Clips!"}, ts), f"{date}_best-clips")

    def test_sync_posted_location_moves_video_and_cover_both_ways(self):
        clips_dir = self.final / "clips"
        clips_dir.mkdir(parents=True)
        video = clips_dir / "2026-12-31_tarik_ace.mp4"
        video.write_bytes(b"mp4")
        cover = final_files.cover_path_for(video)
        cover.write_bytes(b"jpg")
        self.state["processed"]["clip1"] = {"final_file": video.relative_to(self.tmp).as_posix()}

        moved = self._sync("clip1", True)
        self.assertEqual(moved, self.final / "posted" / "clips" / video.name)
        self.assertTrue(moved.is_file())
        self.assertTrue(final_files.cover_path_for(moved).is_file())
        self.assertFalse(video.exists())
        self.assertEqual(self.state["processed"]["clip1"]["final_file"], "videos/final/posted/clips/2026-12-31_tarik_ace.mp4")

        back = self._sync("clip1", False)
        self.assertEqual(back, video)
        self.assertTrue(video.is_file())
        self.assertTrue(cover.is_file())

    def test_rename_and_delete_update_state_and_block_traversal(self):
        clips_dir = self.final / "clips"
        clips_dir.mkdir(parents=True)
        video = clips_dir / "2026-12-31_old.mp4"
        video.write_bytes(b"mp4")
        final_files.cover_path_for(video).write_bytes(b"jpg")
        self.state["processed"]["clip1"] = {"final_file": video.relative_to(self.tmp).as_posix()}

        self.assertIsNone(final_files.resolve_under_final(self.final, "../secret.mp4"))
        with self.assertRaisesRegex(ValueError, "valid file name"):
            final_files.rename_final_file("clip1", "clips/2026-12-31_old.mp4", "   ", base_dir=self.tmp, final_dir=self.final, load_state_fn=lambda: self.state, save_state_fn=self.state.update)

        renamed = final_files.rename_final_file("clip1", "clips/2026-12-31_old.mp4", "Better Name!", base_dir=self.tmp, final_dir=self.final, load_state_fn=lambda: self.state, save_state_fn=self.state.update)
        self.assertEqual(renamed.name, "Better Name!.mp4")
        self.assertTrue(final_files.cover_path_for(renamed).is_file())
        self.assertEqual(self.state["processed"]["clip1"]["final_file"], "videos/final/clips/Better Name!.mp4")

        final_files.delete_final_file("clip1", "clips/Better Name!.mp4", base_dir=self.tmp, final_dir=self.final, load_state_fn=lambda: self.state, save_state_fn=self.state.update)
        self.assertFalse(renamed.exists())
        self.assertFalse(final_files.cover_path_for(renamed).exists())
        self.assertNotIn("final_file", self.state["processed"]["clip1"])

    def test_organize_existing_finals_is_safe_and_idempotent(self):
        old_clip = self.final / "FunnyClip-Abc.mp4"
        old_clip.write_bytes(b"clip")
        test_file = self.final / "FunnyClip-Abc_hook_test.mp4"
        test_file.write_bytes(b"test")
        untracked = self.final / "RawClip-XYZ.mp4"
        untracked.write_bytes(b"raw")
        (self.cut / "RawClip-XYZ.mp4").write_bytes(b"cut")
        posting.save_source("FunnyClip-Abc", {"title": "Epic Play", "channel": "tarik"})
        posting.add_post("FunnyClip-Abc", "TikTok", file=old_clip.name)
        self.state["processed"]["FunnyClip-Abc"] = {"final_file": "videos/final/FunnyClip-Abc.mp4"}

        summary = final_files.organize_existing_finals(
            base_dir=self.tmp, final_dir=self.final,
            load_state_fn=lambda: self.state, save_state_fn=self.state.update,
        )
        self.assertEqual(summary["moved"], 2)
        self.assertEqual(summary["archived"], 1)
        self.assertEqual(final_files.unorganized_mp4(self.final), [])
        self.assertTrue((self.final / "archive" / test_file.name).is_file())
        self.assertEqual(len(list((self.final / "posted" / "clips").glob("*.mp4"))), 1)
        self.assertEqual(len(list((self.final / "clips").glob("*.mp4"))), 1)

        rerun = final_files.organize_existing_finals(
            base_dir=self.tmp, final_dir=self.final,
            load_state_fn=lambda: self.state, save_state_fn=self.state.update,
        )
        self.assertEqual((rerun["moved"], rerun["archived"]), (0, 0))

    def test_social_caption(self):
        desc = "Clip from tarik on Twitch\nhttps://clips.twitch.tv/X\n\n#tarik #valorant #twitchclips"
        self.assertEqual(posting.social_caption("Epic clutch!", desc), "Epic clutch!\n\n#tarik #valorant #twitchclips")
        self.assertEqual(posting.social_caption("Just title", ""), "Just title")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not installed")
    def test_save_cover_creates_jpeg_next_to_video(self):
        clips_dir = self.final / "clips"
        clips_dir.mkdir(parents=True)
        video = clips_dir / "sample.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=160x90:r=10:d=1", "-c:v", "libx264", str(video)], check=True)
        with mock.patch.object(gui_web, "FINAL_DIR", self.final):
            res = gui_web.Api().save_cover("clips/sample.mp4", 0.5)
        self.assertTrue(res["ok"])
        cover = final_files.cover_path_for(video)
        self.assertTrue(cover.is_file() and cover.stat().st_size > 0)
        self.assertEqual(res["cover"], "clips/sample_cover.jpg")


if __name__ == "__main__":
    unittest.main()
