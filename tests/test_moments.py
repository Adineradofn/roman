import unittest
from unittest import mock

import numpy as np

from scripts import moments


class MomentTests(unittest.TestCase):
    def test_loud_parts_are_found_anywhere_in_a_long_video(self):
        hop, duration = 0.5, 3 * 3600
        levels = np.full(int(duration / hop), 0.02, dtype=np.float32)
        levels[int(5000 / hop):int(9000 / hop)] = 0.1
        for time in (1500, 7000, 10500):
            levels[int(time / hop):int((time + 5) / hop)] = 0.6
        levels[:20] = levels[-20:] = 0.9
        found = moments.from_sound(levels, hop, duration)
        self.assertTrue(all(m["start"] > 30 and m["end"] < duration - 30 for m in found))
        for time in (1500, 7000, 10500):
            hits = [m for m in found if m["start"] <= time - 10 and m["end"] >= time + 5]
            self.assertEqual(len(hits), 1, time)
            self.assertLessEqual(hits[0]["end"] - hits[0]["start"], 45)

    def test_a_long_funny_part_is_kept_whole_and_very_long_ones_stop_at_the_limit(self):
        hop, duration = 0.5, 3000
        levels = np.full(int(duration / hop), 0.02, dtype=np.float32)
        levels[int(1000 / hop):int(1060 / hop)] = 0.5
        levels[int(1025 / hop):int(1030 / hop)] = 0.02
        levels[int(2000 / hop):int(2200 / hop)] = 0.5
        levels[int(1800 / hop):int(1802 / hop)] = 0.4
        found = moments.from_sound(levels, hop, duration)
        minute = next(m for m in found if m["start"] <= 1000 < m["end"])
        self.assertGreaterEqual(minute["end"], 1060)
        self.assertLessEqual(minute["end"] - minute["start"], moments.LONGEST)
        self.assertTrue(any(2000 <= m["end"] and m["start"] <= 2200 and m["end"] - m["start"] >= 80 for m in found))
        for m in found:
            self.assertTrue(moments.SHORTEST <= m["end"] - m["start"] <= moments.LONGEST, m)
        ordered = sorted(found, key=lambda m: m["start"])
        self.assertTrue(all(a["end"] <= b["start"] for a, b in zip(ordered, ordered[1:])))

    def test_replays_grow_while_the_graph_stays_high_and_end_at_a_quiet_point(self):
        replays = [(i * 10.0, i * 10.0 + 10, 0.3) for i in range(100)]
        for i in range(40, 45):
            replays[i] = (i * 10.0, i * 10.0 + 10, 0.9)
        self.assertEqual(moments.from_replays(replays, 1000)[0], (400.0, 450.0, 0.9))
        levels = np.full(2000, 0.3, dtype=np.float32)
        levels[int(453 / 0.5)] = 0.001
        info = {"duration": 1000.0, "replays": replays, "sound_mb": 5}
        with mock.patch.object(moments, "sound_levels", return_value=(levels, 0.5)):
            best = max(moments.find_moments("u", info), key=lambda m: m["score"])
        self.assertEqual(best["end"], 454)
        with mock.patch.object(moments, "sound_levels", side_effect=moments.MomentError("x")), mock.patch.object(moments.fetch, "log"):
            best = max(moments.find_moments("u", info), key=lambda m: m["score"])
        self.assertEqual((best["start"], best["end"]), (385, 455))

    def test_quiet_and_empty_sound_gives_nothing(self):
        self.assertEqual(moments.from_sound([], 0.5, 100), [])
        self.assertEqual(moments.from_sound(np.zeros(5000), 0.5, 2500), [])
        self.assertEqual(moments.from_sound(np.full(5000, 0.1), 0.5, 2500), [])

    def test_replays_skip_the_opening_and_stay_apart(self):
        replays = [(i * 10.0, i * 10.0 + 10, 0.3) for i in range(100)]
        replays[0] = (0.0, 10.0, 1.0)
        replays[50] = (500.0, 510.0, 0.9)
        replays[51] = (510.0, 520.0, 0.85)
        parts = moments.from_replays(replays, 1000)
        self.assertEqual(parts[0], (500.0, 520.0, 0.9))
        self.assertNotIn(0.0, [part[0] for part in parts])
        starts = sorted(part[0] for part in parts)
        self.assertTrue(all(b - a >= 40 for a, b in zip(starts, starts[1:])))

    def test_short_steps_need_no_sound_and_long_steps_are_narrowed_down(self):
        short = {"duration": 1000.0, "replays": [(i * 10.0, i * 10.0 + 10, i / 100) for i in range(100)]}
        with mock.patch.object(moments, "sound_levels") as sound:
            self.assertTrue(moments.find_moments("u", short))
            sound.assert_not_called()
        levels = np.full(20000, 0.02, dtype=np.float32)
        levels[int(550 / 0.5):int(555 / 0.5)] = 0.5
        coarse = {"duration": 10000.0, "replays": [(i * 100.0, i * 100.0 + 100, 1.0 if i == 5 else 0.1) for i in range(100)]}
        with mock.patch.object(moments, "sound_levels", return_value=(levels, 0.5)):
            found = moments.find_moments("u", coarse)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]["start"] < 550 and found[0]["end"] >= 555)
        levels[int(590 / 0.5):int(640 / 0.5)] = 0.5
        with mock.patch.object(moments, "sound_levels", return_value=(levels, 0.5)):
            found = moments.find_moments("u", coarse)
        self.assertEqual(len(found), 1)
        self.assertGreaterEqual(found[0]["end"], 640)


if __name__ == "__main__":
    unittest.main()
