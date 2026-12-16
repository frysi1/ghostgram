import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Tests"))
from GGSimulator import target


def runtime(version, devices, available=True):
    return {"name": "iOS " + version, "version": version, "identifier": version,
            "isAvailable": available,
            "supportedDeviceTypes": [{"name": name, "identifier": name} for name in devices]}


class SimulatorTests(unittest.TestCase):
    def test_device_specific_runtime_cannot_steal_the_screenshot(self):
        target_phone = "iPhone 16 Pro Max"
        systems = [runtime("27.2", ["iPhone Duo"]), runtime("27.2", ["iPhone 17", target_phone]),
                   runtime("27.1", [target_phone]), runtime("27.3", [target_phone], False)]
        for order in (systems, systems[::-1]):
            self.assertEqual(target({"runtimes": order, "devicetypes": []}), (target_phone, "27.2"))

    def test_latest_multi_display_is_skipped(self):
        systems = [runtime("27.3", ["iPhone Duo"]), runtime("27.2", ["iPhone 17"])]
        self.assertEqual(target({"runtimes": systems, "devicetypes": []}), ("iPhone 17", "27.2"))

    def test_incompatible_inventory_fails_explicitly(self):
        with self.assertRaises(ValueError):
            target({"runtimes": [runtime("27.2", ["iPhone Duo", "iPad Pro"])], "devicetypes": []})
