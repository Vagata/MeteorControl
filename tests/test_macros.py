import unittest
from meteor_macros import validate
class MacroTests(unittest.TestCase):
    def test_valid(self):
        d={"schema":1,"name":"Example","actions":[{"type":"keys","keys":["CTRL","A"]},{"type":"wait","ms":200},{"type":"text","text":"Hello"}]}
        self.assertEqual(validate(d),d)
    def test_invalid(self):
        for action in ({"type":"wait","ms":3001},{"type":"keys","keys":["A","B"]},{"type":"text","text":"\n"},{"type":"launch","path":"anything"}):
            with self.assertRaises(ValueError):validate({"schema":1,"name":"Test","actions":[action]})
    def test_total_delay(self):
        with self.assertRaises(ValueError):validate({"schema":1,"name":"Test","actions":[{"type":"wait","ms":3000}]*6})
