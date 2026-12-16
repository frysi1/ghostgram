"""Run unmodified, Foundation-only Ghostgram test suites on the cloud Linux host."""
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / "Ghostgram/Features"
SUITES = {
    "CallsMedia": ["CallsMedia/Sources/Settings/GGCallRecordingMode.swift", "CallsMedia/Tests/*.swift"],
    "Appearance": ["Appearance/Settings/Sources/GGAppearanceChoices.swift", "Appearance/Tests/*.swift"],
    "Interface": ["Interface/Sources/Settings/GGAvatarCorners.swift", "Interface/Tests/*.swift"],
    "Messages": ["Messages/Sources/Pipeline/Core/*.swift", "Messages/Tests/*.swift"],
    "RegDate": ["RegDate/Sources/Model/*.swift", "RegDate/Sources/Estimate/*.swift",
                "RegDate/Sources/Store/*.swift", "RegDate/Sources/Format/GGRegDateDisplay.swift",
                "RegDate/Sources/Remote/GGRegDateRemoteResponse.swift", "RegDate/Tests/**/*.swift"],
    "Shared": ["Shared/Sources/Extras/GGMuteIntervals.swift", "Shared/Sources/GhostMode/GGSendDelaySeconds.swift",
               "Shared/Sources/Messages/GGScrollToNextMerge.swift", "Shared/Tests/*.swift"],
    "AntiDelete.Quote": ["Shared/Sources/AntiDelete/Model/GGAntiDeleteQuote.swift",
                         "AntiDelete/Tests/GGAntiDeleteQuoteTests.swift"],
    "GGSettingsUI": ["../GGSettingsUI/Sources/Model/GGMenuGroupCount.swift",
                     "../GGSettingsUI/Tests/GGMenuGroupCountTests.swift"],
}


def run_suite(name, patterns, work):
    sources = []
    tests = []
    for pattern in patterns:
        files = sorted(FEATURES.glob(pattern))
        if not files:
            raise ValueError(f"No sources for {pattern}")
        sources.extend(files)
    for path in sources:
        if "Tests" not in path.parts:
            continue
        text = path.read_text()
        discovered = 0
        for cls, body in re.findall(r"class (\w+): XCTestCase \{(.*?)\n\}", text, re.S):
            cases = re.findall(r"func (test\w+)\(\)", body)
            discovered += len(cases)
            tests.append("testCase([" + ",".join(f'("{case}", {cls}.{case})' for case in cases) + "])")
        if discovered != len(re.findall(r"func test\w+\(", text)):
            raise ValueError(f"Unregistered tests in {path}")
    if not tests:
        raise ValueError(f"No tests found in {name}")
    main = work / "main.swift"
    main.write_text("import XCTest\nXCTMain([\n" + ",\n".join(tests) + "\n])\n")
    executable = work / name
    subprocess.run(["swiftc", "-warnings-as-errors", *sources, main, "-o", executable], check=True)
    subprocess.run([executable], check=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for suite, patterns in SUITES.items():
            print(f"Testing {suite}", flush=True)
            run_suite(suite, patterns, Path(tmp))
