"""Require actual process, OSLog and UI evidence for every recorded simulator scenario."""
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from GGLaunchEvents import check, check_heartbeats
from GGCheckScreen import verify


def require(value, description):
    if not value:
        raise ValueError(description)


def analyze(folder):
    smoke = (folder / "smoke.txt").read_text()
    system = (folder / "system.log").read_text().splitlines()
    check(system)
    events = defaultdict(dict)
    for line in system:
        match = re.search(r'Ghostgram\[(\d+):[^]]+\] \[org.ghostgram.app:Startup\] (\S+)$', line)
        if match:
            events[match[1]][match[2]] = datetime.strptime(line[:23], "%Y-%m-%d %H:%M:%S.%f")
    frames = dict(re.findall(r"^([\w-]+): PID (\d+) still running at \d+s$", smoke, re.M))
    require(set(frames) == {"storage-error", "private-03", "private-10", "private-25", "reopen", "default"},
            "Incomplete smoke test")
    pid = frames["private-25"]
    require(pid == frames["private-03"] == frames["private-10"], "Application relaunched during capture")
    require(len(set(frames.values())) == 4 and set(frames.values()) == set(events), "Process mismatch")
    check_heartbeats(system, pid)
    report = {"source": "recorded simulator diagnostics", "stages_ms": {}, "screenshots": {}}
    for scenario in ("storage-error", "private-25", "reopen", "default"):
        records = events[frames[scenario]]
        stages = ["launch.begin"]
        if scenario == "storage-error":
            stages += ["storage.directory-failed", "launch.failure-controller-installed", "scene.failure-visible"]
            require("logger.ready" not in records, "Failed to cover pre-logger error")
        else:
            stages += ["storage.ready", "logger.ready", "passcode.configured", "ghostgram.ready",
                       "storage.write-test-passed", "account-manager.ready", "window.visible",
                       "shared-context.ready", "interface.authorization-presented"]
            if scenario in ("private-25", "reopen"):
                require("storage.group-unavailable.using-private" in records, "No private fallback")
                require("keychain.private.accessible" in records, "No private keychain access")
        if scenario == "private-25":
            require("settings.changed" in records, "Settings did not change")
            stages += ["interface.main-queue-5s", "interface.main-queue-20s"]
        if scenario == "reopen":
            require(records["settings.reset"] >= records["settings.reloaded"], "No settings round trip")
        times = [records[stage] for stage in stages]
        require(times == sorted(times), "Invalid launch order in " + scenario)
        report["stages_ms"][scenario] = {stage: round((records[stage] - times[0]).total_seconds() * 1000)
                                           for stage in stages}
    for name in frames:
        path = folder / (name + ".png")
        require(path.stat().st_size > 0, "Missing screenshot")
        if name != "private-03":
            verify(path, subprocess.check_output(["tesseract", str(path), "stdout", "-l", "eng"], text=True))
        report["screenshots"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    require((folder / "launch.mp4").stat().st_size > 0, "No video")
    return report


if __name__ == "__main__":
    result = analyze(Path(sys.argv[1]))
    result["source_run"] = sys.argv[2]
    result["source_commit"] = sys.argv[3]
    Path(sys.argv[4]).write_text(json.dumps(result, indent=2) + "\n")
