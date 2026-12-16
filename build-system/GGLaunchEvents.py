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


if __name__ == "__main__":
    with open(sys.argv[1]) as log:
        check(log)
