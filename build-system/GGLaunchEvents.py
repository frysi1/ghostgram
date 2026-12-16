"""Inspect simctl log stream --style compact events, excluding its predicate banner."""
import re
import sys


def check(lines):
    seen = False
    for line in lines:
        # The banner quotes our predicate verbatim, including ReportCrash and Ghostgram.
        if not re.match(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d', line):
            continue
        if "[org.ghostgram.app:Startup]" in line:
            seen = True
        if re.search(r'\bReportCrash\[\d+:[^]]+\].*Ghostgram|watchdog transgression', line, re.I):
            raise ValueError("Crash or watchdog event detected: " + line.strip())
    if not seen:
        raise ValueError("No timestamped startup events from the app")


def check_heartbeats(lines, pid):
    names = [line.strip().split()[-1] for line in lines if f"Ghostgram[{pid}:" in line]
    last = -1
    for name in ("interface.authorization-presented", "interface.main-queue-5s", "interface.main-queue-20s"):
        if name not in names or names.index(name) <= last:
            raise ValueError(f"Missing or out-of-order {name} for simulator PID {pid}")
        last = names.index(name)


if __name__ == "__main__":
    with open(sys.argv[1]) as log:
        if len(sys.argv) > 2:
            check_heartbeats(log, int(sys.argv[2]))
        else:
            check(log)
