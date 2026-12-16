from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "build-system"))
import GGParity


class PortContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {str(p.relative_to(ROOT)): p.read_text() for p in (ROOT / "Ghostgram").rglob("*.swift")}
        cls.settings, cls.rows, cls.modules = GGParity.entries(cls.sources)

    def test_expanded_activity_settings(self):
        keys = [k for k in self.settings if k.startswith("ghostMode.activityShown.")]
        self.assertEqual(len(keys), 12)
        self.assertTrue(all(self.settings[k][0] == "GGAccountSetting<Bool>" for k in keys))

    def test_opt_in_settings_not_retired(self):
        migrations = self.sources["Ghostgram/Features/Messages/Sources/GGMessagesMigrations.swift"]
        for key in ["copyProtectionBypass", "forwardAttribution", "keepSelfDestructingMedia",
                    "screenshotBypass", "contentRestrictionsBypass"]:
            self.assertEqual(self.settings["restrictions." + key][:2], ("GGSetting<Bool>", "false"))
            self.assertIn("to: GGMessagesSettings." + key, migrations)
            self.assertNotIn('"restrictions.' + key + '"', migrations)
        self.assertIn("GGMessagesSettings.forwardAttribution.value && !hideNames",
                      self.sources["Ghostgram/Features/Shared/Sources/Messages/GGForwardCopy.swift"])

    def test_original_entry_points(self):
        for key in ["nickBadge.screen", "nickBadge.isEnabled", "more.nickBadge",
                    "add.standard", "add.customEmoji", "add.recent", "add.typed",
                    "messageMenu.saveToCloud", "messageMenu.forwardWithoutAuthor"]:
            self.assertIn(key, self.rows)
        for index, key in enumerate(["editor", "incomingRadius", "outgoingRadius", "padding", "width",
                                     "backgroundOpacity", "outlineOpacity", "reset", "hideTails"], 1):
            original = "appearance.bubbles." + key
            self.assertEqual(self.rows[original][0], ["GGAppearanceMenu.messagesBubbles", str(100 * index)])
            self.assertIn('alternateOf: "' + original + '"', self.sources[self.rows[original][1]])

    def test_port_preserves_later_modules(self):
        self.assertTrue({"RegDate", "TikTok"} <= self.modules.keys())
