import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from scripts import find_clips, finish, montages, posting, render_look as look, sound, speak, stitch, storage, voices_only

GUI = Path(__file__).resolve().parents[1] / "gui"


def run_js(code):
    script = f"global.window={{}};require({json.dumps(str(GUI / 'draw.js'))});require({json.dumps(str(GUI / 'player.js'))});{code}"
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def tone(path, seconds, frequency=440, volume=0.3):
    samples = np.sin(2 * np.pi * frequency * np.arange(int(seconds * 48000)) / 48000) * volume * 32767
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(48000)
        handle.writeframes(samples.astype("<i2").tobytes())


def level(path, start, end, frequency):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    samples = np.frombuffer(raw, np.float32)[int(start * 8000):int(end * 8000)]
    return float(abs(np.mean(samples * np.exp(-2j * np.pi * frequency * np.arange(len(samples)) / 8000))) * 2)


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cut, self.final, self.raw = (self.tmp / "videos" / name for name in ("cut", "final", "raw"))
        self.sounds = self.tmp / "data" / "sound"
        for folder in (self.cut, self.final, self.raw, self.sounds / "files", self.tmp / "data" / "posts"):
            folder.mkdir(parents=True)
        for target, name, value in (
            (finish, "CUT_DIR", self.cut), (finish, "FINAL_DIR", self.final), (finish, "BASE_DIR", self.tmp), (finish, "CONFIG_FILE", self.tmp / "config.json"),
            (montages, "BASE_DIR", self.tmp), (montages, "MONTAGE_DIR", self.tmp / "data" / "montages"), (stitch, "BASE_DIR", self.tmp), (stitch, "log", lambda text: None),
            (sound, "SOUND_DIR", self.sounds), (sound, "FILES_DIR", self.sounds / "files"), (posting, "POSTS_DIR", self.tmp / "data" / "posts"),
            (storage, "RAW_DIR", self.raw), (storage, "READY_DIR", self.tmp / "videos" / "ready"), (voices_only, "CUT_DIR", self.cut),
        ):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write_cut(self, clip_id, duration=3, **data):
        (self.cut / f"{clip_id}.json").write_text(json.dumps({"clip_id": clip_id, "duration": duration, "bursts": [], **data}), encoding="utf-8")
        (self.cut / f"{clip_id}.mp4").write_bytes(b"video")


class TrimAndZoomTests(unittest.TestCase):
    def test_a_trim_keeps_at_least_a_second_and_the_whole_clip_is_no_trim(self):
        self.assertIsNone(look.clean_trim({"start": 0, "end": 10}, 10))
        self.assertIsNone(look.clean_trim({"start": 4, "end": 4.5}, 10))
        self.assertIsNone(look.clean_trim({"start": "x"}, 10))
        self.assertEqual(look.clean_trim({"start": 2, "end": 99}, 10), {"start": 2, "end": 10})

    def test_zooms_are_sorted_kept_apart_and_limited(self):
        zooms = look.clean_zooms([{"start": 4, "end": 6, "x": 2, "y": 0.5, "amount": 9}, {"start": 1, "end": 5, "x": 0.1, "y": 0.1}, {"start": 7, "end": 7.1, "x": 0, "y": 0}, "bad"], 10)
        self.assertEqual([(zoom["start"], zoom["end"], zoom["x"], zoom["amount"]) for zoom in zooms], [(1, 5, 0.1, 1.5), (5, 6, 1, 4.0)])

    def test_captions_and_zooms_follow_the_trim(self):
        data = {"duration": 10, "trim": {"start": 2, "end": 6}, "bursts": [], "zooms": [{"start": 1, "end": 4, "x": 0.5, "y": 0.5}],
                "captions": [{"start": 0, "end": 1, "text": "gone"}, {"start": 3, "end": 7, "text": "kept", "words": [3]}]}
        part = look.played_part(data)
        self.assertEqual((part["start"], part["end"]), (2, 6))
        self.assertEqual([(item["text"], item["start"], item["end"], item["words"]) for item in part["captions"]], [("kept", 1, 4, [1])])
        self.assertEqual([(item["start"], item["end"]) for item in part["zooms"]], [(0, 2)])

    def test_inner_cuts_remap_captions_zooms_and_duration(self):
        self.assertEqual(look.clean_cuts([{"start": 2, "end": 5}, {"start": 4, "end": 6}, {"start": 8, "end": 8.01}], 10), [{"start": 2, "end": 6}])
        self.assertEqual(look.clean_cuts([{"start": 0, "end": 9.5}], 10), [])
        data = {
            "duration": 10,
            "cuts": [{"start": 3, "end": 5}],
            "bursts": [],
            "zooms": [{"start": 6, "end": 8, "x": 0.5, "y": 0.5}],
            "captions": [
                {"start": 1, "end": 2.5, "text": "before", "words": [1, 1.5]},
                {"start": 3.5, "end": 4.5, "text": "cut"},
                {"start": 6, "end": 8, "text": "after", "words": [6, 7]},
            ],
        }
        part = look.played_part(data)
        self.assertEqual(part["kept"], [(0.0, 3.0), (5.0, 10.0)])
        self.assertEqual(part["duration"], 8.0)
        self.assertEqual([(item["text"], item["start"], item["end"], item.get("words")) for item in part["captions"]], [
            ("before", 1, 2.5, [1, 1.5]),
            ("after", 4.0, 6.0, [4.0, 5.0]),
        ])
        self.assertEqual([(item["start"], item["end"]) for item in part["zooms"]], [(4.0, 6.0)])

    def test_suggested_zooms_are_during_speech(self):
        zooms = look.suggest_zooms({"duration": 30, "bursts": [{"start": 3, "end": 6, "text": "a"}, {"start": 20, "end": 23, "text": "b"}]}, 0.2, 0.3)
        self.assertEqual([(zoom["start"], zoom["end"]) for zoom in zooms], [(3, 6.3), (20, 23.3)])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_preview_shows_the_same_zoom_and_ducking_as_the_render(self):
        zoom = {"start": 1, "end": 3, "x": 0.1, "y": 0.6, "amount": 2, "smooth": True}
        found = run_js(f"console.log(JSON.stringify([0.5,1.1,2].map(t=>window.romanDraw.zoomView([{json.dumps(zoom)}],t,{{ramp:{look.ZOOM_RAMP}}},1000,1000))))")
        self.assertEqual(found[0], [0, 0, 1000, 1000])
        ease = (0.1 / look.ZOOM_RAMP) ** 2 * (3 - 2 * 0.1 / look.ZOOM_RAMP)
        self.assertAlmostEqual(found[1][2], 1000 / (1 + ease), 3)
        self.assertEqual([round(value) for value in found[2]], [0, 350, 500, 500])
        parts, times = [(1, 2), (2.5, 4), (8, 9)], [0.5, 0.9, 1.5, 2.2, 4.3, 6, 8.5]
        rules = {"quiet": sound.QUIET, "before": sound.QUIET_IN, "after": sound.QUIET_OUT}
        shown = run_js(f"const P=window.romanPlayer;console.log(JSON.stringify({times}.map(t=>P.quieterAt(t,P.joined({json.dumps(parts)},{sound.QUIET_JOIN}),{json.dumps(rules)}))))")
        np.testing.assert_allclose(shown, sound.quieter_at(np.array(times), parts), atol=1e-6)


class ButtonTests(unittest.TestCase):
    def test_nothing_to_save_counts_as_saved(self):
        for name in ("edit.js", "app.js"):
            source = (GUI / name).read_text(encoding="utf-8")
            self.assertIn("saving: Promise.resolve(true)", source, name)
            self.assertNotIn("saving: Promise.resolve()", source, name)

    def test_every_voice_has_an_example(self):
        self.assertEqual({path.stem for path in (GUI / "voices").glob("*.m4a")}, set(speak.VOICES))


class RecipeTests(ProjectCase):
    def test_a_montage_never_changes_the_clip(self):
        self.write_cut("a", 10, trim={"start": 1, "end": 9})
        before = (self.cut / "a.json").read_bytes()
        montage_id = montages.create("My  montage", ["a", "../bad"])
        recipe = montages.read(montage_id)
        self.assertEqual((recipe["title"], recipe["orientation"], [item["clip"] for item in recipe["items"]]), ("My montage", "horizontal", ["a"]))
        recipe["items"][0].update(trim={"start": 0, "end": 5}, length=10)
        montages.save(montage_id, recipe)
        self.assertEqual(montages.parts(montage_id)[0]["data"]["trim"], {"start": 0, "end": 5})
        self.write_cut("a", 7, trim=None)
        self.assertIsNone(montages.parts(montage_id)[0]["data"]["trim"])
        self.write_cut("a", 10, trim={"start": 1, "end": 9})
        self.assertEqual((self.cut / "a.json").read_bytes(), before)

    def test_labels_are_the_streamer_unless_typed(self):
        recipe = montages.clean({"items": [], "labels": True})
        self.assertEqual(montages.label_of(recipe, {"clip": "a"}, {"streamer": "tarik"}), "tarik")
        self.assertEqual(montages.label_of(recipe, {"clip": "a", "label": ""}, {"streamer": "tarik"}), "")
        self.assertEqual(montages.label_of(montages.clean({"items": []}), {"clip": "a"}, {"streamer": "tarik"}), "")

    def test_montage_keeps_its_own_hook(self):
        self.write_cut("a", 10)
        mid = montages.create("Hooked", ["a"])
        recipe = montages.read(mid)
        recipe["hook"] = {"text": "WAIT FOR IT", "top": 250, "seconds": 4}
        montages.save(mid, recipe)
        saved = montages.read(mid)
        self.assertEqual(saved["hook"], {"text": "WAIT FOR IT", "top": 250, "seconds": 4})

    def test_wrong_ids_and_missing_clips_give_a_clear_message(self):
        with self.assertRaisesRegex(ValueError, "deleted"):
            montages.read("montage-../../x")
        montage_id = montages.create("", ["gone"])
        with self.assertRaisesRegex(ValueError, "moved or deleted"):
            stitch.make(montage_id)
        with self.assertRaisesRegex(ValueError, "at least one clip"):
            stitch.make(montages.create("", []))

    def test_a_full_drive_stops_before_rendering(self):
        self.write_cut("a")
        with mock.patch.object(look, "video_details", return_value={"rate": "30/1"}), mock.patch.object(stitch.shutil, "disk_usage", return_value=mock.Mock(free=1000)), \
             mock.patch.object(look, "render_look") as render:
            with self.assertRaisesRegex(ValueError, "free space"):
                stitch.make(montages.create("", ["a"]))
        render.assert_not_called()

    def test_chapters_follow_the_youtube_rules(self):
        self.assertEqual(stitch.chapters([("a", 20), ("b", 20)]), [])
        found = stitch.chapters([("a", 12), ("b", 4), ("c", 30), ("d", 15), ("e", 5)])
        self.assertEqual([(item["start"], item["title"]) for item in found], [(0, "a"), (12, "b"), (46, "d")])
        self.assertEqual(stitch.frame_rate(["30/1", "60000/1001"]), 60)
        self.assertEqual(stitch.frame_rate(["30/1", "24/1"]), 30)

    def test_the_description_has_chapters_credits_and_tags(self):
        title, text = posting.suggested_text({"montage": {"title": "Best", "chapters": [{"start": 0, "title": "a <b>"}, {"start": 3725, "title": "c"}], "credits": [
            {"streamer": "tarik", "url": "https://clips.twitch.tv/A", "game": "VALORANT"}, {"streamer": "tarik", "url": "https://clips.twitch.tv/B", "game": "VALORANT"}]}})
        self.assertEqual(title, "Best")
        self.assertIn("0:00 a (b)\n1:02:05 c", text)
        self.assertIn("tarik: https://clips.twitch.tv/A https://clips.twitch.tv/B", text)
        self.assertIn("#valorant", text.lower())


class StorageTests(ProjectCase):
    def test_only_files_that_nothing_needs_can_go(self):
        for clip in ("a", "b"):
            self.write_cut(clip)
            (self.raw / f"{clip}.mp4").write_bytes(b"raw")
        (self.raw / "new.mp4").write_bytes(b"raw")
        (self.cut / "a.voices.wav").write_bytes(b"x")
        montages.create("", ["b"])
        old = time.time() - 7200
        for name in ("used.wav", "unused.wav"):
            path = self.sounds / "files" / name
            path.write_bytes(b"x")
            os.utime(path, (old, old))
        (self.sounds / "files" / "fresh.wav").write_bytes(b"x")
        sound.save("a", {"voices": [{"file": "used.wav", "seconds": 1}]})
        with (
            mock.patch.object(storage, "load_state", return_value={"processed": {"a": {}, "b": {}}}),
            mock.patch.object(finish, "made_by_preview", return_value=True),
            mock.patch.object(storage, "CACHE_SEGMENTS_DIR", self.raw.parent / "no_segments"),
            mock.patch.object(look, "PROXY_DIR", self.raw.parent / "no_proxies"),
            mock.patch.object(storage.speak, "installed", return_value=False),
        ):
            self.assertEqual(set(storage.removable()), {"source/a", "source/b", "cut/a", "sound/unused.wav"})
            freed, stayed = storage.delete(["cut/a", "cut/b", "source/new", "source/../x"])
        self.assertEqual((freed > 0, stayed), (True, 3))
        self.assertFalse(list(self.cut.glob("a.*")))
        self.assertTrue((self.cut / "b.mp4").exists() and (self.raw / "new.mp4").exists())


class FinderTests(unittest.TestCase):
    def test_names_links_and_doubles(self):
        self.assertEqual(find_clips.clean_names("tarik, @TenZ\nhttps://www.twitch.tv/shroud/clips TARIK bad-name!"), ["tarik", "TenZ", "shroud"])

    def test_most_watched_first_and_a_reason_for_every_problem(self):
        def look_up(name, period):
            if name == "gone":
                raise RuntimeError("ERROR: gone does not exist")
            if name == "slow":
                raise RuntimeError("timeout")
            return [{"id": name + str(n), "views": n} for n in (1, 5)] if name == "good" else []

        with mock.patch.object(find_clips, "_clips_of", side_effect=look_up), mock.patch.object(find_clips.fetch, "log"):
            clips, problems = find_clips.find(["good", "gone", "slow", "empty"], "7d")
        self.assertEqual([clip["views"] for clip in clips], [5, 1])
        self.assertEqual({item["name"]: item["reason"] for item in problems}, {"gone": "missing", "slow": "failed", "empty": "none"})


class VoiceTests(unittest.TestCase):
    def test_numbers_signs_and_own_spellings_are_written_as_words(self):
        self.assertEqual(speak.spoken_text("#1: 1v5 & $20", {}).lower().count("$"), 0)
        self.assertIn("twenty dollars", speak.spoken_text("$20"))
        self.assertIn("first", speak.spoken_text("the 1st"))
        self.assertEqual(speak.spoken_text("Aceu wins, not aceus", {"aceu": "ace you"}), "ace you wins, not aceus")
        self.assertEqual((speak.clean_speed("x"), speak.clean_speed(9), speak.clean_speed(float("nan"))), (1.0, speak.SPEED_MAX, 1.0))

    def test_all_sound_comes_back_when_the_model_keeps_everything(self):
        samples = np.random.default_rng(1).normal(0, 0.1, (2, 60000)).astype(np.float32)
        kept = voices_only.separate(samples, lambda loud: (np.ones_like(loud), np.zeros_like(loud)))
        np.testing.assert_allclose(kept, samples, atol=1e-3)
        silent = voices_only.separate(samples, lambda loud: (np.zeros_like(loud), np.ones_like(loud)))
        self.assertLess(np.abs(silent).max(), 1e-3)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not installed")
class SoundTests(ProjectCase):
    def setUp(self):
        super().setUp()
        self.video = self.tmp / "video.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=160x90:r=30:d=6", "-f", "lavfi", "-i", "sine=f=440:d=6", "-c:v", "libx264", "-c:a", "aac", str(self.video)], check=True)
        for name, frequency in (("music", 1000), ("voice", 2000)):
            tone(self.sounds / "files" / f"{name}.wav", 1.5, frequency)

    def test_music_repeats_and_gets_quieter_during_speech(self):
        choices = {"clip_volume": 100, "music": [{"file": "music.wav", "seconds": 1.5, "volume": 100, "fade_in": 0, "fade_out": 0}], "voices": [{"file": "voice.wav", "seconds": 1.5, "at": 2, "volume": 100}]}
        output = sound.mix(self.video, self.tmp / "out.mp4", choices, [])
        self.assertGreater(level(output, 5, 5.9, 1000), 0.2)
        self.assertLess(level(output, 2.3, 3.2, 1000), level(output, 5, 5.9, 1000) * 0.5)
        self.assertGreater(level(output, 2.3, 3.2, 2000), 0.2)
        self.assertLess(level(output, 0.5, 1.5, 2000), 0.01)
        self.assertLess(level(output, 2.3, 3.2, 440), level(output, 5, 5.9, 440) * 0.5)
        self.assertAlmostEqual(look.video_details(output)["duration"], 6, delta=0.05)
        self.assertEqual([path.name for path in self.tmp.glob("_roman*")], [])

    def test_a_typed_voice_stays_only_when_it_is_added(self):
        files = self.sounds / "files"
        for name in ("trial-a.wav", "trial-b.wav", "trial-c.wav"):
            (files / name).write_bytes(b"x")
        self.assertEqual(sound.keep_trial("trial-a.wav"), "voice-a.wav")
        for name in ("trial-a.wav", "music.wav", "../video.mp4"):
            with self.assertRaisesRegex(ValueError, "gone"):
                sound.keep_trial(name)
        sound.save("clip", {"voices": [{"file": "voice-a.wav", "seconds": 1}]})
        for name in ("voice-a.wav", "trial-b.wav", "music.wav", "missing.wav"):
            sound.discard(name)
        self.assertEqual({path.name for path in files.iterdir()}, {"voice-a.wav", "trial-c.wav", "music.wav", "voice.wav"})
        sound.clear_trials()
        self.assertFalse((files / "trial-c.wav").exists())

    def test_a_file_without_sound_is_refused(self):
        bad = self.tmp / "bad.mp3"
        bad.write_bytes(b"not sound")
        with self.assertRaisesRegex(ValueError, "no sound"):
            sound.add_file(bad, "music")
        quiet = self.tmp / "quiet.wav"
        tone(quiet, 2, 500, 0.02)
        item = sound.add_file(quiet, "voice", "Quiet")
        self.assertAlmostEqual(sound.loudness(sound.file_path(item["file"])), sound.TARGET_LOUDNESS, delta=1.5)
        self.assertIsNone(sound.file_path("../bad.mp3"))


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not installed")
class StitchTests(ProjectCase):
    def clip(self, clip_id, size, rate, audio, **data):
        sounds = ["-f", "lavfi", "-i", "sine=f=500:d=2", "-c:a", "aac", "-shortest"] if audio else []
        self.write_cut(clip_id, 2, **data)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={size}:r={rate}:d=2", *sounds, "-c:v", "libx264", "-preset", "ultrafast", str(self.cut / f"{clip_id}.mp4")], check=True)
        posting.update_record(clip_id, lambda record: record.update(source={"streamer": clip_id, "title": f"Title {clip_id}", "url": f"https://clips.twitch.tv/{clip_id}"}))

    def test_different_clips_become_one_video_and_leave_nothing_behind(self):
        self.clip("a", "320x180", 30, True, zooms=[{"start": 0, "end": 1, "x": 0.2, "y": 0.2}])
        self.clip("b", "180x320", 25, False)
        montage_id = montages.create("Two", ["a", "b", "a"])
        recipe = montages.read(montage_id)
        recipe["items"][2].update(trim={"start": 0.5, "end": 2}, length=2)
        montages.save(montage_id, recipe)
        steps = []
        with mock.patch.object(finish, "saved_look", return_value={"background": "blur", "margin_v": 400, "font_size": 42, "orientation": "vertical"}):
            output = stitch.make(montage_id, lambda number, total: steps.append((number, total)))
            details = look.video_details(output)
            self.assertAlmostEqual(details["duration"], 5.5, delta=0.05)
            self.assertEqual(look.picture_size(output), (1920, 1080))
            self.assertEqual(steps, [(1, 4), (2, 4), (3, 4), (4, 4)])
            self.assertEqual(output.parent, self.final / "montages")
            self.assertEqual([path.name for path in (self.final / "montages").iterdir()], [output.name])
            self.assertLess(level(output, 2.3, 3.7, 500), 0.01)
            self.assertGreater(level(output, 4.3, 5.2, 500), 0.05)
            self.assertEqual(stitch.make(montage_id), output)
            other_id = montages.create("Other", ["b"])
            other_stem = stitch.final_files.montage_stem(other_id, montages.read(other_id))
            other = self.final / "montages" / f"{other_stem}.mp4"
            other.write_bytes(b"not from Roman")
            made = stitch.make(other_id)
            self.assertEqual((made.name, other.read_bytes()), (f"{other_stem}_2.mp4", b"not from Roman"))
        self.assertEqual([item["streamer"] for item in posting.read_record(montage_id)["montage"]["credits"]], ["a", "b"])

    def test_a_failed_montage_leaves_nothing_behind(self):
        self.clip("a", "320x180", 30, True)
        with mock.patch.object(finish, "saved_look", return_value={"background": "blur", "margin_v": 400, "font_size": 42, "orientation": "vertical"}), \
             mock.patch.object(stitch.sound, "mix", side_effect=RuntimeError("full")):
            with self.assertRaises(RuntimeError):
                stitch.make(montages.create("", ["a"]))
        self.assertEqual([p for p in self.final.rglob("*") if p.is_file()], [])


if __name__ == "__main__":
    unittest.main()
