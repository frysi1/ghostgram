#!/bin/bash
# Run only against a fresh simulator owned by this job, never a developer's existing app.
set -euo pipefail
cd "$(dirname "$0")/.."
bundle=org.ghostgram.app
work=$(mktemp -d)
udid=""
stream_pid=""
record_pid=""
stop_recording() {
    if [[ -n "$record_pid" ]]; then
        kill -INT "$record_pid" 2>/dev/null || true
        wait "$record_pid" || true
        record_pid=""
    fi
}
finish() {
    stop_recording
    if [[ -n "$stream_pid" ]]; then kill "$stream_pid" 2>/dev/null || true; fi
    if [[ -n "$udid" ]]; then
        xcrun simctl shutdown "$udid" || true
        xcrun simctl delete "$udid" || true
    fi
    rm -rf "$work"
}
trap finish EXIT
mkdir -p diagnostics
swiftc build-system/Tests/GGCheckScreen.swift -o "$work/check-screen"
unzip -q "${1:-${GG_SIM_PACKAGE:-bazel-bin/Telegram/Telegram.ipa}}" 'Payload/*' -d "$work"
xcrun simctl list -j > "$work/simulators.json"
python3 build-system/Tests/GGSimulator.py "$work/simulators.json" > "$work/target"
read -r device runtime < "$work/target"
echo "Booting $device on $runtime" | tee diagnostics/smoke.txt
udid=$(xcrun simctl create "Ghostgram Launch $GITHUB_RUN_ID" "$device" "$runtime")
xcrun simctl bootstatus "$udid" -b
xcrun simctl install "$udid" "$work/Payload/Ghostgram.app"
data=$(xcrun simctl get_app_container "$udid" "$bundle" data)
private="$data/Library/Application Support/GhostgramPrivate"
mkdir -p "$(dirname "$private")"
test ! -e "$private"
predicate='(subsystem == "org.ghostgram.app" AND category == "Startup") OR ((process == "SpringBoard" OR process == "runningboardd" OR process == "ReportCrash") AND (eventMessage CONTAINS "org.ghostgram.app" OR eventMessage CONTAINS "Ghostgram"))'
xcrun simctl spawn "$udid" log stream --style compact --predicate "$predicate" > diagnostics/system.log &
stream_pid=$!
sleep 2
# Make creation of the private directory fail before the logger can be installed.
touch "$private"
launch() {
    local result
    result=$(xcrun simctl launch "$udid" "$bundle" "$@")
    app_pid=${result##*: }
    [[ "$app_pid" =~ ^[0-9]+$ ]]
    started=$SECONDS
    echo "$result" | tee -a diagnostics/smoke.txt
}
capture() {
    local delay=$((started + $1 - SECONDS))
    if ((delay > 0)); then sleep "$delay"; fi
    kill -0 "$app_pid"
    xcrun simctl io "$udid" screenshot "diagnostics/$2.png"
    echo "$2: PID $app_pid still running at $((SECONDS-started))s" | tee -a diagnostics/smoke.txt
}
stop_app() {
    kill -0 "$app_pid"
    xcrun simctl terminate "$udid" "$bundle"
}
launch --gg-test-no-app-group
capture 8 storage-error
stop_app
rm "$private"
# Exercise the exact same application and signing context with a writable sandbox.
if [[ $# == 0 ]]; then
    xcrun simctl io "$udid" recordVideo --codec=h264 --force diagnostics/launch.mp4 > "$work/video.log" 2>&1 &
    record_pid=$!
    for _ in {1..30}; do
        if grep -q 'Recording started' "$work/video.log"; then break; fi
        sleep 0.1
    done
fi
export SIMCTL_CHILD_GG_DISPOSABLE_SIMULATOR=1
launch --gg-test-no-app-group --gg-test-main-queue --gg-write-settings
capture 3 private-03
capture 10 private-10
stop_recording
capture 25 private-25
if [[ $# == 0 ]]; then
    # simctl launch can return several seconds before didFinishLaunching. The
    # second heartbeat runs 20 seconds after the auth UI, not after launch.
    # Allow for log stream buffering and check this PID again after flushing.
    deadline=$((SECONDS + 45))
    while ! grep -Eq "Ghostgram\[$app_pid:.*interface.main-queue-20s" diagnostics/system.log; do
        kill -0 "$app_pid"
        if (( SECONDS >= deadline )); then break; fi
        sleep 1
    done
    heartbeat_pid="$app_pid"
    echo "Main queue observation ended at $((SECONDS-started))s for PID $app_pid" | tee -a diagnostics/smoke.txt
fi
stop_app
test -d "$private/telegram-data/logs/app-logs"
test -d "$private/telegram-data/accounts-metadata"
# Reopen the populated database, then run without any storage override.
launch --gg-test-no-app-group --gg-read-settings
capture 10 reopen
stop_app
unset SIMCTL_CHILD_GG_DISPOSABLE_SIMULATOR
launch
capture 12 default
stop_app
sleep 2
kill "$stream_pid" 2>/dev/null || true
wait "$stream_pid" || true
stream_pid=""
grep -F '[org.ghostgram.app:Startup]' diagnostics/system.log > diagnostics/startup.log
cat diagnostics/startup.log
test "$(grep -Fc 'interface.authorization-presented' diagnostics/startup.log)" -ge 3
python3 build-system/GGLaunchEvents.py diagnostics/system.log
for stage in storage.directory-failed scene.failure-visible storage.group-unavailable.using-private logger.pending logger.ready keychain.private.accessible passcode.configured ghostgram.ready storage.write-test-passed account-manager.ready shared-context.ready window.visible interface.authorization-presented; do
    grep -Fq "$stage" diagnostics/startup.log || { echo "Missing startup event $stage"; exit 1; }
done
if [[ $# == 0 ]]; then
    for stage in settings.changed settings.reloaded settings.reset; do
        grep -Fq "$stage" diagnostics/startup.log || { echo "Missing settings event $stage"; exit 1; }
    done
    python3 build-system/GGLaunchEvents.py diagnostics/startup.log "$heartbeat_pid"
    test -s diagnostics/launch.mp4
fi
# Allow a slow first frame. The settled UI must be visible in each scenario.
frames=(diagnostics/{storage-error,private-10,private-25,reopen,default}.png)
if "$work/check-screen" "${frames[@]}" | tee -a diagnostics/smoke.txt; then
    echo "Vision verified all settled screens"
else
    status=$?
    # A missing label is a real test failure. Only switch engines on a Vision runtime error.
    if [[ "$status" != 75 ]]; then exit "$status"; fi
    if ! command -v tesseract >/dev/null; then
        HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1 brew install tesseract
    fi
    python3 build-system/Tests/GGCheckScreen.py "${frames[@]}" | tee -a diagnostics/smoke.txt
fi
