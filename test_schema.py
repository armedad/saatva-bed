import unittest

from schema import device_schema, home_assistant_config


class SchemaTests(unittest.TestCase):
    def test_two_side_devices(self):
        schema = home_assistant_config()
        self.assertEqual(schema["schema_version"], 1)
        self.assertEqual(len(schema["devices"]), 2)
        sides = set()
        for device in schema["devices"]:
            platforms = {entity["platform"] for entity in device["entities"]}
            self.assertEqual(platforms, {"button", "cover"})
            names = {entity["id"] for entity in device["entities"]}
            self.assertTrue(
                {
                    "head",
                    "foot",
                    "head_up_short",
                    "memory_1",
                    "zero_g",
                    "anti_snore",
                    "tv",
                    "massage_mode",
                    "head_massage_up",
                    "foot_massage_down",
                    "massage_timer_10",
                    "save_memory_1",
                }.issubset(names)
            )
            head = next(entity for entity in device["entities"] if entity["id"] == "head")
            self.assertEqual(head["actions"]["open"]["tool"], "start_head_up")
            self.assertEqual(head["actions"]["stop"]["tool"], "stop")
            side = head["actions"]["open"]["arguments"]["side"]
            sides.add(side)
            self.assertNotEqual(side, "both")
            save = next(entity for entity in device["entities"] if entity["id"] == "save_memory_1")
            self.assertTrue(save["actions"]["press"]["arguments"]["confirm"])
        self.assertEqual(sides, {"QRRM153912", "QRRM147600"})

    def test_device_schema_alias(self):
        self.assertEqual(device_schema(), home_assistant_config())


if __name__ == "__main__":
    unittest.main()
