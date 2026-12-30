import unittest

from bridge import BedBridge, resolve_side


RECEIVERS = {
    "QRRM153912": "57:4C:54:01:CF:0A",
    "QRRM147600": "57:4C:54:7A:25:A2",
}
SIDE = "QRRM153912"
SIDE_ADDRESS = RECEIVERS[SIDE]


class FakeLink:
    def __init__(self) -> None:
        self.connected_addresses: list[str] = []
        self.holds: list[tuple[str, tuple[str, ...]]] = []
        self.stops = 0

    async def ensure_connected(self, addresses: list[str]) -> None:
        self.connected_addresses = list(dict.fromkeys([*self.connected_addresses, *addresses]))

    async def start_hold(self, command: str, addresses: list[str] | None = None) -> None:
        self.holds.append((command, tuple(addresses or [])))

    async def stop_hold(self, addresses: list[str] | None = None) -> None:
        self.stops += 1

    async def disconnect(self) -> None:
        self.connected_addresses = []

    async def tap(self, name: str, addresses: list[str] | None = None) -> None:
        return None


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


class BridgeMoveTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.bridge = BedBridge(
            {
                "idle_seconds": 90,
                "max_move_seconds": 30,
                "pulse_seconds": 0.01,
                "receivers": dict(RECEIVERS),
                "labels": {},
            }
        )
        self.link = FakeLink()
        self.bridge.link = self.link

    async def asyncTearDown(self) -> None:
        await self.bridge.close()

    async def test_short_press_stops_same_continuous_move(self) -> None:
        await self.bridge.start("head_up", SIDE)
        holds_after_start = len(self.link.holds)
        result = await self.bridge.pulse("head_up", SIDE)
        self.assertTrue(result["stopped"])
        self.assertFalse(result["pulse"])
        self.assertIsNone(result["moving"])
        self.assertEqual(len(self.link.holds), holds_after_start)
        self.assertNotIn(SIDE_ADDRESS, self.bridge.moving)

    async def test_short_press_still_pulses_when_idle(self) -> None:
        result = await self.bridge.pulse("head_up", SIDE)
        self.assertTrue(result["pulse"])
        self.assertFalse(result.get("stopped"))
        self.assertEqual(self.link.holds[-1][0], "head_up")
        self.assertIsNone(result["moving"])

    async def test_other_direction_short_press_still_pulses(self) -> None:
        await self.bridge.start("head_up", SIDE)
        result = await self.bridge.pulse("head_down", SIDE)
        self.assertTrue(result["pulse"])
        self.assertFalse(result.get("stopped"))
        self.assertEqual(self.link.holds[-1][0], "head_down")
        self.assertIsNone(result["moving"])


if __name__ == "__main__":
    unittest.main()
