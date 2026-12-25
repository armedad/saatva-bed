import unittest

from protocol import command_frame, frame


class ProtocolTests(unittest.TestCase):
    def test_known_frames(self):
        self.assertEqual(frame(0x24), bytes.fromhex("6E 01 00 24 93"))
        self.assertEqual(frame(0x25), bytes.fromhex("6E 01 00 25 94"))
        self.assertEqual(frame(0x26), bytes.fromhex("6E 01 00 26 95"))
        self.assertEqual(frame(0x27), bytes.fromhex("6E 01 00 27 96"))
        self.assertEqual(frame(0x31), bytes.fromhex("6E 01 00 31 A0"))
        self.assertEqual(frame(0x45), bytes.fromhex("6E 01 00 45 B4"))
        self.assertEqual(frame(0x46), bytes.fromhex("6E 01 00 46 B5"))
        self.assertEqual(command_frame("head_up"), bytes.fromhex("6E 01 00 24 93"))
        self.assertEqual(command_frame("flat"), bytes.fromhex("6E 01 00 31 A0"))
        self.assertEqual(command_frame("head_massage_up"), bytes.fromhex("6E 01 00 4C BB"))
        self.assertEqual(command_frame("massage_mode"), bytes.fromhex("6E 01 00 48 B7"))
        self.assertEqual(command_frame("massage_timer_10"), bytes.fromhex("6E 01 00 5F CE"))
        self.assertEqual(command_frame("massage_timer_20"), bytes.fromhex("6E 01 00 63 D2"))

    def test_right_head_bank(self):
        self.assertEqual(frame(0x24, side=1), bytes.fromhex("6E 01 01 24 94"))


if __name__ == "__main__":
    unittest.main()
