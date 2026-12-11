import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from meteor_background import startup_command
from meteor_control_v014 import read_settings, icon_image

class BackgroundTests(unittest.TestCase):
    def test_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(read_settings(Path(d) / "missing.json"),
                             {"close_to_tray": False, "start_rgb": False})
    def test_invalid_settings(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.write_text('{"close_to_tray": true, "start_rgb": "true"}')
            self.assertEqual(read_settings(p), {"close_to_tray": True, "start_rgb": False})
            p.write_text("[]")
            self.assertFalse(read_settings(p)["start_rgb"])
    def test_frozen_command(self):
        exe = r"C:\Program Files\Meteor Control\MeteorControl.exe"
        self.assertEqual(startup_command(exe, frozen=True),
                         subprocess.list2cmdline([exe, "--minimized"]))
    def test_script_command(self):
        exe = r"C:\Example Folder\pythonw.exe"
        script = Path("meteor_control_v014.py").resolve()
        self.assertEqual(startup_command(exe, script, frozen=False),
                         subprocess.list2cmdline([exe, str(script), "--minimized"]))
    def test_icon(self):
        self.assertEqual(icon_image().size, (64, 64))
