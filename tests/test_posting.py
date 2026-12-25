import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import fetch, posting


class PostingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        patch = mock.patch.object(posting, "POSTS_DIR", self.dir / "posts")
        patch.start()
        self.addCleanup(patch.stop)

    def test_suggestions_use_the_hook_then_the_twitch_title(self):
        posting.save_source("clip-1", {"title": "Funny clip", "channel": "xQc", "categories": ["Just Chatting"]}, "https://clips.twitch.tv/clip-1")
        title, description = posting.suggested_text(posting.read_record("clip-1"))
        self.assertEqual(title, "Funny clip")
        self.assertEqual(description, "Clip from xQc on Twitch\nhttps://clips.twitch.tv/clip-1\n\n#xqc #justchatting #twitchclips")
        record = posting.update_record("clip-1", lambda r: r.update(hook="Wait\nfor it"))
        self.assertEqual(posting.suggested_text(record)[0], "Wait for it")

    def test_youtube_videos_are_not_called_twitch_clips(self):
        posting.save_source("yt", {"title": "Talk", "channel": "Ado"}, "https://www.youtube.com/watch?v=abc")
        description = posting.suggested_text(posting.read_record("yt"))[1]
        self.assertEqual(description, "Clip from Ado on YouTube\nhttps://www.youtube.com/watch?v=abc\n\n#ado")

    def test_missing_details_leave_no_odd_hashtags(self):
        self.assertEqual(posting.suggested_text({}), ("", "#twitchclips"))
        self.assertEqual(posting.source_details({"categories": [None]})["game"], "")

    def test_typed_text_is_kept_and_clearing_it_goes_back(self):
        posting.save_source("a", {"title": "Old", "channel": "x"})
        suggested = posting.suggested_text(posting.read_record("a"))[1]
        self.assertEqual(posting.save_text("a", "Mine", suggested).get("title"), "Mine")
        self.assertNotIn("description", posting.read_record("a"))
        self.assertNotIn("title", posting.save_text("a", "  ", ""))

    def test_posts_are_added_checked_and_removed(self):
        with self.assertRaises(ValueError):
            posting.add_post("a", "YouTube", "javascript:alert(1)")
        with self.assertRaises(ValueError):
            posting.add_post("a", "MySpace")
        with self.assertRaises(ValueError):
            posting.add_post("../a", "YouTube")
        post = posting.add_post("a", "TikTok", "https://www.tiktok.com/@me/video/1")["posts"][0]
        self.assertEqual(posting.remove_post("a", post["at"], "TikTok")["posts"], [])

    def test_final_files_match_their_clip(self):
        clips = ["v1_moment_1-2", "v1_moment_1-20", "Abc-9"]
        self.assertEqual(posting.clip_for_file("v1_moment_1-20_hook_1", clips), "v1_moment_1-20")
        self.assertEqual(posting.clip_for_file("abc-9_hook", clips), "Abc-9")
        self.assertEqual(posting.clip_for_file("other", clips), "other")

    def test_fetch_keeps_details_and_a_bad_file_does_not_stop_it(self):
        details = self.dir / "x.details"
        details.write_text('{"title": "T", "channel": "C", "categories": ["G"]}\n', encoding="utf-8")
        fetch.save_clip_details("x", "https://clips.twitch.tv/x", details)
        details.write_text("not json", encoding="utf-8")
        fetch.save_clip_details("y", "https://clips.twitch.tv/y", details)
        self.assertFalse(details.exists())


if __name__ == "__main__":
    unittest.main()
