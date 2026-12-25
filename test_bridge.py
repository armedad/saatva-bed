import unittest

from bridge import resolve_side


RECEIVERS = {
    "QRRM153912": "57:4C:54:01:CF:0A",
    "QRRM147600": "57:4C:54:7A:25:A2",
}


class BridgePayloadTests(unittest.TestCase):
    def test_both_sides(self):
        self.assertEqual(
            resolve_side("both", RECEIVERS),
            ["57:4C:54:01:CF:0A", "57:4C:54:7A:25:A2"],
        )

    def test_named_receiver(self):
        self.assertEqual(resolve_side("QRRM153912", RECEIVERS), ["57:4C:54:01:CF:0A"])

    def test_unknown_side(self):
        with self.assertRaises(ValueError):
            resolve_side("left", RECEIVERS)


if __name__ == "__main__":
    unittest.main()
