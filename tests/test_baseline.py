"""Offline regression checks; never open HID, audio or a Tk window."""
import unittest
from pathlib import Path
import numpy as np
from meteor_core_v013 import load_layout, packet, DEVICE, COUNT
from meteor_control_v013 import executable_name, parse_profile
from meteor_audio import analyze, audio_color, AUDIO_MODES

ROOT = Path(__file__).resolve().parents[1]

class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.layout = load_layout(ROOT / "meteor_layout_es_normalized.json")

    def test_map(self):
        self.assertEqual(COUNT, 126)
        self.assertEqual(len(self.layout), 98)
        self.assertEqual(len(set(self.layout.values())), 98)
        self.assertEqual(len(set(range(COUNT)) - self.layout.keys()), 28)
        self.assertEqual(self.layout[0], "Esc")

    def test_packet(self):
        frame = [(0, 0, 0)] * COUNT
        frame[0], frame[-1] = (1, 2, 3), (253, 254, 255)
        report = packet(frame)
        self.assertEqual(len(report), 520)
        self.assertEqual(report[:8], bytes.fromhex("09 08 00 00 01 00 7A 01"))
        self.assertEqual(report[8:11], bytes((1, 2, 3)))
        self.assertEqual(report[383:386], bytes((253, 254, 255)))
        self.assertEqual(report[386:], bytes(134))

    def test_invalid_packet(self):
        with self.assertRaises(ValueError):
            packet([(0, 0, 0)] * 125)

    def test_executable(self):
        self.assertEqual(executable_name(r"C:\Games\WOW.EXE"), "wow.exe")

    def test_profile(self):
        profile = dict(device=DEVICE, schema_version=1,
                       colors={str(i): [1, 2, 3] for i in self.layout},
                       paint=[10, 20, 30], brightness=80, period=5,
                       gamma=1.5, mode="Reactive", fps="30")
        self.assertEqual(parse_profile(profile, self.layout)[2], "Reactive")
        profile["brightness"] = 101
        with self.assertRaises(ValueError):
            parse_profile(profile, self.layout)

    def test_audio(self):
        silence = np.zeros((4096, 2))
        left, right, bands = analyze(silence, 48000, np)
        self.assertEqual((left, right, *bands), (0.,) * 22)
        tone = np.sin(2 * np.pi * 440 * np.arange(4096) / 48000)
        left, right, bands = analyze(np.column_stack((tone, tone * 0)), 48000, np)
        self.assertGreater(left, .5)
        self.assertEqual(right, 0.)
        self.assertGreater(max(bands), .5)
        for mode in AUDIO_MODES:
            rgb = audio_color(mode, .3, 2, [left, right, *bands], .2, (255, 0, 0))
            self.assertEqual(len(rgb), 3)
            self.assertTrue(all(0 <= v <= 255 for v in rgb))

if __name__ == "__main__":
    unittest.main()
