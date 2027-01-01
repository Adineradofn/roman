import json
import os
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from scripts import process, render_look as look

IMPACT = Path(r"C:\Windows\Fonts\impact.ttf")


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

    def test_every_word_keeps_its_time_until_the_cut_is_saved(self):
        words = [{"word": f" {text}", "start": at, "end": at + 0.3, "probability": 1} for text, at in (("I", 2), ("really", 2.3), ("...", 2.6), ("like", 2.7), ("this.", 4))]
        segments = [mock.Mock(words=words), mock.Mock(words=[], text="and that", start=6, end=8)]
        bursts = process.fit_bursts(process._segments_to_bursts(segments), 1, 20)
        self.assertEqual([(b["text"], b["words"]) for b in bursts], [("I really like", [1, 1.3, 1.7]), ("this.", [3]), ("and that", [5, 5.35])])

    def test_words_with_a_hyphen_stay_together(self):
        words = [{"word": text, "start": at, "end": at + 0.3} for text, at in ((" self", 1), ("-improvement.", 1.3), (" 14", 2), ("-day", 2.2))]
        self.assertEqual([(b["text"], b["words"]) for b in process.make_bursts(words)], [("self-improvement. 14-day", [1, 2])])

    def test_processing_again_keeps_the_settings_of_the_clip(self):
        args = process.parse_args(["--cut-only", "--again", "--file", "a.mp4"])
        with mock.patch.object(process.look, "read_cut", return_value={"bursts": [], "cut_mode": "none"}):
            self.assertTrue(process.needs_cut("a", {"cut_mode": "none", "subtitles_in": "english"}, args))


class InterestingTests(unittest.TestCase):
    def test_clips_up_to_90_seconds_stay_whole(self):
        for length, whole in ((90, True), (200, False)):
            with mock.patch.object(process, "get_media_duration", return_value=length), mock.patch.object(process, "log"), \
                 mock.patch.object(process, "pick_audio_activity_window", return_value={"start": 5, "end": 35, "reason": "audio"}):
                window = process.pick_interesting_window("ffmpeg", Path("x.mp4"), "x", {}, {"interesting_duration": 30}, audio=[0])
            self.assertEqual(window["end"] - window["start"] == length, whole)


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

    def test_edited_words_keep_the_time_they_are_spoken(self):
        data = json.loads((self.tmp / "a.json").read_text(encoding="utf-8"))
        self.assertFalse(look.has_word_times(data))
        data["bursts"] = [{"start": 0, "end": 1, "text": "helo there", "words": [0, 0.4]}, {"start": 1, "end": 2, "text": "my friend", "words": [1, 1.4]}]
        (self.tmp / "a.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertTrue(look.has_word_times(data))
        self.assertEqual(look.all_captions(data)[0]["words"], [0, 0.4, 1, 1.4])
        self.edit("hello there my friend")
        self.edit("hello my old friend")
        saved = look.read_cut(self.tmp, "a")
        self.assertEqual(look.all_captions(saved)[0]["words"], [0, 1, 1.2, 1.4])
        self.assertNotIn("words", saved["captions"][0])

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

    def test_the_face_cam_is_kept_apart_from_other_edits(self):
        look.save_face(self.tmp, "a", "v1", {"on": True, "box": [0.9, -1, 0.5, 0.4], "game": 500})
        self.edit("x", "bad line", "last")
        data = look.read_cut(self.tmp, "a")
        self.assertEqual(data["face"], {"on": True, "box": [0.9, 0.0, 0.1, 0.4], "game": 100, "split": None})
        self.assertEqual(data["captions"][0]["text"], "x")

    def test_bad_face_values_fall_back(self):
        off = {"on": False, "box": None, "game": 50, "split": None}
        for face in (None, {"on": True}, {"on": True, "box": [0, 0, 0.01, 1]}, {"on": True, "box": "abcd", "game": "x"}, {"on": True, "box": [0, 0, float("nan"), 1]}):
            self.assertEqual(look.clean_face(face), off)
        self.assertEqual(look.clean_face(None, [0, 0, 0.5, 0.5], 20), {"on": False, "box": [0, 0, 0.5, 0.5], "game": 20, "split": None})

    def test_the_face_part_follows_the_shape_of_the_box(self):
        sizes = [look.face_layout({"box": [0, 0, w, h], "game": 0}, 1920, 1080, 1080, 1920) for w, h in ((0.25, 0.25), (0.5, 0.1), (0.1, 0.9))]
        self.assertEqual([size["top"] for size in sizes], [606, 576, 864])
        self.assertEqual(sizes[0]["game"], [0, 0, 886, 1080])
        for size in sizes:
            self.assertAlmostEqual(size["face"][2] / size["face"][3], 1080 / size["top"], delta=0.03)

    def test_bad_hook_values_fall_back(self):
        self.assertEqual(look.clean_hook({"text": None, "top": "x", "seconds": "nan"}), {"text": "", "top": look.HOOK_TOP, "seconds": 0})
        self.assertEqual(look.clean_hook(None, 500, "2.0"), {"text": "", "top": 500, "seconds": 2})


class FaceSplitTests(unittest.TestCase):
    BOX = [0, 0, 0.25, 0.25]

    def top(self, split):
        face = look.clean_face({"on": True, "box": self.BOX, "split": split})
        return look.face_layout(face, 1920, 1080, 1080, 1920)["top"]

    def test_the_split_decides_the_height_of_the_face(self):
        self.assertEqual([self.top(split) for split in (0.5, 0.1, 0.9)], [960, 480, 1440])
        self.assertEqual({self.top(split) for split in (None, "x", 0, 9, float("nan"))}, {self.top(None)})
        layout = look.face_layout(look.clean_face({"box": self.BOX, "split": 0.75, "game": 100}), 1920, 1080, 1080, 1920)
        x, y, w, h = layout["game"]
        self.assertEqual((x, w), (0, 1920))
        self.assertAlmostEqual(w / h, 1080 / 480, delta=0.02)
        self.assertGreater(y, 0)

    def test_a_video_that_was_set_up_before_ignores_the_remembered_split(self):
        remembered = {"box": [0.5, 0.5, 0.4, 0.4], "game": 10, "split": 0.7}
        self.assertEqual(look.clean_face(None, **remembered)["split"], 0.7)
        self.assertIsNone(look.clean_face({"on": True, "box": self.BOX, "game": 50}, **remembered)["split"])


class HookImageTests(unittest.TestCase):
    def test_size_and_color(self):
        small, big = look.draw_hook("Hi", 1080, 40), look.draw_hook("Hi", 1080, 120, color="#fcee0a")
        self.assertGreater(big.height, small.height * 2.5)
        self.assertIn((252, 238, 10, 255), {color for _, color in big.getcolors(100000)})
        self.assertEqual([look.clean_size(value, "hook_size") for value in ("90", None, "x", 0, 999)], [90, 64, 64, 64, 64])

    @unittest.skipUnless(os.path.isfile(r"C:\Windows\Fonts\seguiemj.ttf"), "needs the Windows emoji font")
    def test_emoji_have_a_black_outline_that_is_never_cut_off(self):
        for size in (32, 64, 160):
            image = look.draw_hook("\U0001f680\U0001f62d\u2764\ufe0f", 1080, size)
            alpha = image.getchannel("A")
            left, top, right, bottom = alpha.getbbox()
            self.assertTrue(left > 0 and top > 0 and right < image.width and bottom < image.height, size)
            row = [image.getpixel((x, image.height // 2)) for x in range(image.width)]
            first = next(pixel for pixel in row if pixel[3] > 200)
            self.assertLess(max(first[:3]), 40)
        self.assertEqual(look.draw_hook("\u2764\ufe0f", 1080).size, look.draw_hook("\u2764", 1080).size)

    def test_long_hooks_wrap_inside_the_frame(self):
        one = look.draw_hook("Short", 1080)
        many = look.draw_hook("A very long hook " * 6 + "W" * 60, 1080)
        self.assertGreater(many.height, one.height * 3)
        self.assertLessEqual(many.width, 1080 - 60)
        self.assertIsNone(look.draw_hook("  \n ", 1080))


class StyleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        patch = mock.patch.object(look.fonts, "FONTS_DIR", self.tmp / "fonts")
        patch.start()
        self.addCleanup(patch.stop)

    def lines(self, start, end, **style):
        text = look.build_ass([{"start": start, "end": end, "text": "hi"}], 42, 680, 1080, 1920, style)
        return [line.split(",", 9)[1:3] + [line.split(",", 9)[9]] for line in text.splitlines() if line.startswith("Dialogue")]

    def test_the_standard_look_has_no_movement(self):
        self.assertEqual(self.lines(1, 3), [["0:00:01.00", "0:00:03.00", "hi"]])
        self.assertEqual(look.clean_style({"font": "../x.ttf", "fall_in": "huge", "fall_out": None}), {"font": "", "hook_font": "", "fall_in": "none", "fall_out": "none", "color": "#ffffff", "outline": "thin", "highlight": "", "hook_color": "#ffffff"})
        self.assertIn(",&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,2,", look.build_ass([], 42, 680, 1080, 1920))

    def test_colors_and_outline(self):
        style = {"color": "#FCEE0A", "outline": "thick", "highlight": "red"}
        self.assertEqual(look.clean_style(style)["highlight"], "")
        self.assertIn(",&H000AEEFC,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,7,0,2,", look.build_ass([], 42, 680, 1080, 1920, style))

    def test_each_word_is_colored_while_it_is_spoken(self):
        words = {"start": 1, "end": 3, "text": "one two three", "words": [1, 1.5, 2.2]}
        style = look.clean_style({"highlight": "#0000ff"})
        on, off = r"\1c&HFF0000&", r"\1c&HFFFFFF&"
        self.assertEqual(
            look.highlighted_text(words["text"], words["words"], 1, 3, style),
            rf"{{{on}\t(500,500,{off})}}one {{{off}\t(500,500,{on})\t(1200,1200,{off})}}two {{{off}\t(1200,1200,{on})}}three",
        )
        self.assertEqual(look.highlighted_text(words["text"], words["words"], 2, 3, style), rf"{{{off}}}one {{{on}\t(200,200,{off})}}two {{{off}\t(200,200,{on})}}three")
        for text, times in (("one two", words["words"]), ("one two three", None)):
            self.assertEqual(look.highlighted_text(text, times, 1, 3, style), text)

    def test_falls_never_take_more_than_half_of_a_short_caption(self):
        self.assertEqual(self.lines(0, 0.4, fall_in="slow", fall_out="slow"), [
            ["0:00:00.00", "0:00:00.20", r"{\move(540,1180,540,1240,0,100)\fad(100,0)}hi"],
            ["0:00:00.20", "0:00:00.40", r"{\move(540,1240,540,1300,100,200)\fad(0,100)}hi"],
        ])
        self.assertEqual(self.lines(0, 4, fall_out="fast"), [["0:00:00.00", "0:00:04.00", r"{\move(540,1240,540,1300,3850,4000)\fad(0,150)}hi"]])

    def test_files_that_are_not_fonts_are_refused(self):
        for name, content in (("a.ttf", b"nope"), ("b.ttf", b"\0\1\0\0\0\x09"), ("c.txt", b"x")):
            (self.tmp / name).write_bytes(content)
            with self.assertRaises(look.fonts.FontError):
                look.fonts.add(self.tmp / name)
        with mock.patch.object(look.fonts, "BUILTIN_FONTS_DIR", self.tmp / "no_builtin"):
            self.assertEqual(look.fonts.list_fonts(), [])

    @unittest.skipUnless(IMPACT.is_file(), "needs Impact")
    def test_a_font_is_copied_once_and_missing_letters_use_the_standard_one(self):
        font = look.fonts.add(IMPACT)
        self.assertEqual(look.fonts.add(IMPACT), font)
        with mock.patch.object(look.fonts, "BUILTIN_FONTS_DIR", self.tmp / "no_builtin"):
            self.assertEqual([item["name"] for item in look.fonts.list_fonts()], ["Impact"])
        path = look.fonts.find(font)
        self.assertNotEqual(look.draw_hook("Hello", 1080).tobytes(), look.draw_hook("Hello", 1080, font=path).tobytes())
        self.assertGreater(look.draw_hook("Hi \u05d0\u05d1", 1080, font=path).width, look.draw_hook("Hi", 1080, font=path).width)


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

    def cut(self, source, clip_id="a", words=(), mode="silence", cut_only=True, **options):
        folder = self.tmp / "videos"
        raw = folder / "raw" / f"{clip_id}.mp4"
        raw.parent.mkdir(parents=True, exist_ok=True)
        if not raw.exists():
            shutil.copyfile(source, raw)
        state = {"processed": {}}
        bursts = [{"start": start, "end": start + 0.5, "text": text} for start, text in words]
        opts = {**process.load_options(), "cut_mode": mode, "trim_start_offset": 0, "trim_end_offset": 0, "trim_start": None, "trim_duration": None, "subtitles_in": "english", **options}
        model = mock.Mock()
        model.transcribe.side_effect = lambda *args, **kwargs: (iter(()), mock.Mock(language="en", language_probability=1.0))
        args = process.parse_args(["--cut-only"] if cut_only else [])
        with mock.patch.object(process, "BASE_DIR", self.tmp), mock.patch.object(process, "CUT_DIR", folder / "cut"), \
             mock.patch.object(process, "save_state"), mock.patch.object(process, "log"), \
             mock.patch.object(process, "WhisperModel", side_effect=RuntimeError("not installed")), \
             mock.patch.object(process, "_segments_to_bursts", side_effect=lambda _: [dict(b) for b in bursts]):
            self.assertTrue(process.cut_clip(lambda: model, raw, None, state, opts, args))
        self.tasks = [call.kwargs["task"] for call in model.transcribe.call_args_list]
        return look.read_cut(folder / "cut", clip_id), state["processed"][clip_id], opts, args

    def quiet_source(self, volume, seconds=8):
        path = self.tmp / "quiet.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=320x180:r=30:d={seconds}",
            "-f", "lavfi", "-i", f"sine=d={seconds}", "-af", f"volume='{volume}':eval=frame", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(path),
        ], check=True)
        return path

    WORDS = ((4.2, "one two"), (4.8, "three four"), (5.4, "five six"))

    def test_quiet_clips_stay_whole_until_the_user_chooses(self):
        source = self.quiet_source("between(t,3,6)")
        cut_dir = self.tmp / "videos" / "cut"
        data, _, options, args = self.cut(source, words=self.WORDS)
        self.assertAlmostEqual(data["duration"], 8, delta=0.1)
        self.assertEqual((data["silence"]["answer"], data["silence"]["cut"]), ("", False))
        self.assertAlmostEqual(data["silence"]["share"], 0.6, delta=0.05)
        self.assertFalse(look.silence_pending(data))

        look.save_hook(cut_dir, "a", data["created_at"], {"text": "Hey"})
        with self.assertRaises(ValueError):
            look.save_silence_answer(cut_dir, "a", data["created_at"], "maybe")
        self.assertTrue(look.silence_pending(look.save_silence_answer(cut_dir, "a", data["created_at"], "cut")))
        with mock.patch.object(process, "CUT_DIR", cut_dir):
            self.assertTrue(process.needs_cut("a", options, args))
            data, _, _, _ = self.cut(source, words=((1.4, "one two"), (2, "three four")))
            self.assertFalse(process.needs_cut("a", options, args))
        self.assertAlmostEqual(data["duration"], 3.2, delta=0.15)
        self.assertEqual((data["silence"]["answer"], data["silence"]["cut"], data["hook"]["text"]), ("cut", True, "Hey"))

        look.save_silence_answer(cut_dir, "a", data["created_at"], "keep")
        data, _, _, _ = self.cut(source, words=self.WORDS)
        self.assertAlmostEqual(data["duration"], 8, delta=0.1)
        self.assertFalse(look.silence_pending(data))

    def test_automatic_runs_and_other_modes_do_not_ask(self):
        source = self.quiet_source("between(t,3,6)")
        data, _, _, _ = self.cut(source, "auto", self.WORDS, cut_only=False)
        self.assertNotIn("silence", data)
        self.assertLess(data["duration"], 4)
        data, _, _, _ = self.cut(source, "best", self.WORDS, mode="interesting")
        self.assertIsNone(look.silence_question(data))
        data, _, _, _ = self.cut(self.quiet_source("lt(t,7)"), "little", self.WORDS)
        self.assertIsNone(look.silence_question(data))

    def test_clips_without_speech_are_kept_without_subtitles(self):
        data, entry, _, _ = self.cut(self.source, words=((1, "ha"),))
        self.assertTrue(data["no_speech"])
        self.assertEqual(data["bursts"], [])
        self.assertAlmostEqual(data["duration"], 4, delta=0.1)
        self.assertNotIn("status", entry)

    def test_nothing_is_saved_while_the_speech_model_is_missing(self):
        raw = self.tmp / "videos" / "raw" / "new.mp4"
        raw.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.source, raw)
        printed = []
        with mock.patch.object(process, "BASE_DIR", self.tmp), mock.patch.object(process, "RAW_DIR", raw.parent), \
             mock.patch.object(process, "CUT_DIR", self.tmp / "videos" / "cut"), mock.patch.object(process, "load_state", return_value={}), \
             mock.patch.object(process, "save_state") as save, mock.patch.object(process, "log"), mock.patch("builtins.print", side_effect=lambda *args, **_: printed.append(args[0])), \
             mock.patch.object(process.speech_model, "find", return_value=None), \
             mock.patch.object(process.speech_model, "download", side_effect=process.speech_model.SpeechModelError("internet")):
            self.assertEqual(process.main(["--cut-only", "--file", str(raw)]), 1)
        save.assert_not_called()
        self.assertFalse((self.tmp / "videos" / "cut" / "new.mp4").exists())
        self.assertIn('"status": "speech_tool", "reason": "internet"', printed[-1])

    def test_subtitles_are_english_unless_the_spoken_language_is_chosen(self):
        words = ((0.5, "one two"), (1.5, "three four"))
        data, _, options, args = self.cut(self.source, "lang", words)
        self.assertEqual((self.tasks, data["subtitles_in"]), (["translate"], "english"))
        old = {key: value for key, value in data.items() if key != "subtitles_in"}
        self.assertFalse(process.cut_changed(old, options))
        self.assertTrue(process.cut_changed(old, {**options, "subtitles_in": "spoken"}))
        data, _, _, _ = self.cut(self.source, "lang", words, subtitles_in="spoken")
        self.assertEqual((self.tasks, data["subtitles_in"]), (["transcribe"], "spoken"))

    def test_an_unused_old_setting_does_not_change_the_language(self):
        config = self.tmp / "config.json"
        for text, wanted in (('{"subtitle_task": "transcribe"}', "english"), ('{"subtitles_in": "spoken"}', "spoken"), ('{"subtitles_in": "x"}', "english")):
            config.write_text(text, encoding="utf-8")
            with mock.patch.object(process, "CONFIG_FILE", config):
                self.assertEqual(process.load_options()["subtitles_in"], wanted)

    def test_only_real_silence_is_trimmed_around_the_words(self):
        for volume, length in (("1", 8), ("between(t,1,7.4)", 6.4)):
            for path in (self.tmp / "videos").rglob("t.*"):
                path.unlink()
            data, _, _, _ = self.cut(self.quiet_source(volume), "t", self.WORDS, mode="none")
            self.assertAlmostEqual(data["duration"], length, delta=0.2)

    @unittest.skipUnless(os.name == "nt", "needs Windows file locks")
    def test_a_clip_that_is_open_elsewhere_keeps_its_edits(self):
        self.cut(self.source, words=[(0, "one two three four"), (2, "five six")])
        folder = self.tmp / "videos" / "cut"
        data = look.read_cut(folder, "a")
        look.save_hook(folder, "a", data["created_at"], {"text": "Mine"})
        look.save_face(folder, "a", data["created_at"], {"on": True, "box": [0, 0, 0.5, 0.5]})
        before = (folder / "a.json").read_bytes()
        with (folder / "a.mp4").open("rb"), self.assertRaises(AssertionError):
            self.cut(self.source, words=[(0, "one two three four"), (2, "five six")])
        self.assertEqual((folder / "a.json").read_bytes(), before)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["a.json", "a.mp4"])
        again = self.cut(self.source, words=[(0, "one two three four"), (2, "five six")])[0]
        self.assertEqual((again["hook"]["text"], again["face"]["on"]), ("Mine", True))
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["a.json", "a.mp4"])

    def test_joined_segments_keep_their_full_length(self):
        output = self.tmp / "cut.part"
        ok = process.write_cut_video("ffmpeg", self.source, [(0, 1.5), (2, 3), (3.5, 4)], Fraction(30), True, output)
        self.assertTrue(ok)
        self.assertAlmostEqual(process.get_media_duration("ffprobe", output), 3.0, delta=0.05)

    def make(self, name, *options):
        path = self.tmp / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", *options, str(path)], check=True)
        return path

    def test_sound_that_starts_late_stays_late(self):
        source = self.make(
            "late.mkv", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=30:d=3", "-itsoffset", "1", "-f", "lavfi", "-i", "sine=d=2",
            "-c:v", "libx264", "-c:a", "pcm_s16le",
        )
        output = self.tmp / "late.part"
        self.assertTrue(process.write_cut_video("ffmpeg", source, [(0, 3)], Fraction(30), True, output))
        for path in (source, output):
            sound = abs(process.decode_audio(path))
            self.assertAlmostEqual(int((sound > 0.02).argmax()) / 16000, 1, delta=0.05)

    def test_hdr_gets_normal_colors(self):
        gray = "zscale=pin=bt709:tin=bt709:min=bt709:rin=tv:t=linear:npl=203,format=gbrpf32le,zscale=p=bt2020:t=arib-std-b67:m=bt2020nc:r=tv:npl=203,format=yuv420p10le"
        source = self.make(
            "hdr.mov", "-f", "lavfi", "-i", "color=0x808080:s=160x90:r=30:d=1", "-vf", f"format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,{gray}", "-c:v", "libx265",
            "-x265-params", "log-level=error", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc",
        )
        output = self.tmp / "hdr.part"
        self.assertTrue(process.write_cut_video("ffmpeg", source, [(0, 1)], Fraction(30), False, output))
        picture = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(output), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True,
        ).stdout
        self.assertAlmostEqual(sum(picture) / len(picture), 128, delta=6)
        self.assertEqual(process.picture_fixes("ffmpeg", "ffprobe", output), "")
        self.assertEqual(process.picture_fixes("ffmpeg", "ffprobe", self.source), "")

    def test_more_parts_than_fit_on_one_command_stay_in_sync(self):
        segments = process.snap_segments([(i * 0.03, i * 0.03 + 0.1) for i in range(120)], Fraction(30), 4)
        for with_audio in (True, False):
            output = self.tmp / f"many{with_audio}.part"
            self.assertTrue(process.write_cut_video("ffmpeg", self.source, segments, Fraction(30), with_audio, output))
            self.assertAlmostEqual(process.get_media_duration("ffprobe", output), process.total_duration(segments), delta=0.05)
        self.assertEqual([p.name for p in self.tmp.glob("_cut_*")], [])

    @unittest.skipUnless(IMPACT.is_file(), "needs Impact")
    def test_an_added_font_changes_the_video_even_if_it_shares_a_name(self):
        bursts = [{"start": 0, "end": 2, "text": "WWW iii"}]
        with mock.patch.object(look.fonts, "FONTS_DIR", self.tmp / "fonts"):
            font = look.fonts.add(IMPACT)
            frames = []
            for style in ({}, {"font": font}, {"font": "missing.ttf"}):
                output = self.tmp / "font.mp4"
                ok, error = look.render_look(self.source, bursts, output, background="keep", margin_v=680, font_size=42, orientation="vertical", style=style)
                self.assertTrue(ok, error)
                frames.append(subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", str(output), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout)
        self.assertNotEqual(frames[0], frames[1])
        self.assertEqual(frames[0], frames[2])

    def test_the_face_is_on_top_and_the_game_below(self):
        source = self.tmp / "stream.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=640x360:r=30:d=1", "-vf",
            "drawbox=x=0:y=0:w=160:h=90:color=red:t=fill,drawbox=x=480:y=0:w=160:h=360:color=lime:t=fill", "-c:v", "libx264", str(source),
        ], check=True)

        def colors(face, orientation="vertical"):
            output = self.tmp / "face.mp4"
            ok, error = look.render_look(source, [], output, background="keep", margin_v=680, font_size=42, orientation=orientation, face=face)
            self.assertTrue(ok, error)
            size = look.target_dimensions(orientation)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            self.assertEqual(len(raw), size[0] * size[1] * 3)
            names = {(True, False, False): "red", (False, True, False): "green", (False, False, True): "blue", (False, False, False): "black"}
            return [names[tuple(value > 128 for value in raw[3 * (y * size[0] + x):][:3])] for x, y in ((5, 5), (1070, 590), (5, 620), (1070, 1070))]

        box = [0, 0, 0.25, 0.25]
        self.assertEqual(colors({"on": True, "box": box, "game": 50}), ["red", "red", "blue", "blue"])
        self.assertEqual(colors({"on": True, "box": box, "game": 100}), ["red", "red", "blue", "green"])
        self.assertEqual(colors({"on": False, "box": box}), ["black", "black", "black", "green"])
        self.assertEqual(colors({"on": True, "box": box}, "horizontal")[0], "red")
        self.assertEqual(colors({"on": True, "box": box}, "horizontal")[2], "blue")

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
