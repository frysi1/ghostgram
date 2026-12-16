#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
python3 build-system/GGParity.py
python3 build-system/GGChecks.py
python3 build-system/Make/PostboxImportCheck.py
python3 build-system/Make/QuickJSImportCheck.py
python3 Ghostgram/Strings/check.py --strict
python3 -m unittest discover -s build-system/Make/tests
python3 -m unittest discover -s Ghostgram/Strings/tests
swiftc -warnings-as-errors Ghostgram/GGHooks/TelegramUI/GGLaunchStorage.swift build-system/Tests/GGLaunchStorageTests.swift -o "$work/storage"
"$work/storage"
clang -std=gnu11 -Wall -Wextra -Werror -I Ghostgram/Features/Voice/DSP/PublicHeaders/GGVoiceDSP \
  build-system/Tests/GGVoiceDSPTest.c Ghostgram/Features/Voice/DSP/Sources/GGVoiceDSP.c -lm -pthread -o "$work/dsp"
"$work/dsp"
echo 'Voice DSP passed'
python3 build-system/Tests/GGPortableTests.py
