import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from GGLaunchEvents import check, check_heartbeats

BANNER = 'Filtering the log data using "(process == "ReportCrash" AND composedMessage CONTAINS "Ghostgram")"'
EVENT = '2026-12-16 13:11:12.100 Df Ghostgram[1:a] [org.ghostgram.app:Startup] launch.begin'


class LaunchEventTests(unittest.TestCase):
    def test_log_stream_banner_is_not_a_crash(self):
        check([BANNER, EVENT])

    def test_real_crash_is_fatal(self):
        with self.assertRaisesRegex(ValueError, "Crash or watchdog"):
            check([EVENT, '2026-12-16 13:11:13.104 E ReportCrash[42:b] crash in org.ghostgram.app'])

    def test_watchdog_is_fatal(self):
        with self.assertRaisesRegex(ValueError, "Crash or watchdog"):
            check([EVENT, '2026-12-16 13:11:13.104 E SpringBoard[2:cc] Ghostgram watchdog transgression'])

    def test_empty_log_is_fatal(self):
        with self.assertRaisesRegex(ValueError, "No timestamped"):
            check([BANNER])

    def test_wait_for_the_second_heartbeat_of_the_current_process(self):
        names = ["authorization-presented", "main-queue-5s", "main-queue-20s"]
        events = [f"Ghostgram[17789:abcd] interface.{name}" for name in names]
        check_heartbeats(events, 17789)
        with self.assertRaises(ValueError):
            check_heartbeats(events[:-1], 17789)
        with self.assertRaises(ValueError):
            check_heartbeats(events[:-1] + ["Ghostgram[17:abc] interface.main-queue-20s"], 17789)
        with self.assertRaises(ValueError):
            check_heartbeats(events[::-1], 17789)
