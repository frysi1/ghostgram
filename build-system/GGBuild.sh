#!/bin/bash
# Build Ghostgram for the simulator (debug_sim_arm64), with bazel's progress visible.
#
#   build-system/GGBuild.sh [extra Make.py args...]      e.g. --continueOnError
#
# Config: build-system/ghostgram-configuration.json (gitignored, holds api_id / api_hash /
# team_id; the committed template is ghostgram-configuration.example.json).
# Signing: the simulator ignores signatures, but Make.py still resolves aps-environment from a
# profile whose application-identifier is <team_id>.<bundle_id>. The fake profiles are issued for
# ph.telegra.Telegraph, so the Ghostgram profiles (build-system/ghostgram-codesigning, gitignored)
# are used when present; GG_CODESIGN overrides.
#
# Do not pipe this through grep: bazel's "[N / TOTAL] <action>" line is the only progress
# indicator. The full output goes to the log named below.

set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

CONFIG="build-system/ghostgram-configuration.json"
[ -f "$CONFIG" ] || { echo "ERROR: $CONFIG is missing — copy ghostgram-configuration.example.json and fill in the keys." >&2; exit 1; }

CODESIGN="${GG_CODESIGN:-build-system/ghostgram-codesigning}"
[ -d "$CODESIGN/profiles" ] || CODESIGN="build-system/fake-codesigning"

LOG="${GG_BUILD_LOG:-/tmp/gg-build.log}"
echo "config     : $CONFIG"
echo "signing    : $CODESIGN"
echo "log        : $LOG"
echo

build-system/GGXcodeConfig.sh || exit 1

build-system/GGApplyPatches.sh || exit 1

# GGBuildRelease.sh reuses the patch step only.
[ "${GG_PATCHES_ONLY:-0}" = "1" ] && exit 0

python3 build-system/Make/Make.py --overrideXcodeVersion \
    --cacheDir ~/telegram-bazel-cache \
    build \
    --configurationPath "$CONFIG" \
    --codesigningInformationPath "$CODESIGN" \
    --buildNumber=1 --configuration=debug_sim_arm64 \
    "$@" 2>&1 | tee "$LOG"

# PIPESTATUS[0] is Make.py's status; [1] would be tee's, which is always 0.
status=${PIPESTATUS[0]}
echo
if [ "$status" = "0" ]; then
    echo "BUILD OK"
else
    echo "BUILD FAILED (exit $status) — errors:"
    grep -E "^ERROR:|error: " "$LOG" | head -20
fi
exit "$status"
