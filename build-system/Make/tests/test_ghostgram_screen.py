from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Tests"))
from GGCheckScreen import verify


class ScreenTests(unittest.TestCase):
    def test_blank_or_missing_action_fails(self):
        for text in ("", "Ghostgram", "Start Messaging", "Ghostgram Unable to prepare storage"):
            with self.assertRaises(ValueError):
                verify(Path("private-25.png"), text)

    def test_storage_and_login_are_distinct(self):
        verify(Path("private-10.png"), "Ghostgram\n Start  Messaging")
        verify(Path("storage-error.png"), "Ghostgram\nUnable to prepare application storage.")
        with self.assertRaises(ValueError):
            verify(Path("storage-error.png"), "Ghostgram\nStart Messaging")
