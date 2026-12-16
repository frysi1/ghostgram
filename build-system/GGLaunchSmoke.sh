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
unzip -q "${1:-bazel-bin/Telegram/Telegram.ipa}" 'Payload/*' -d "$work"
xcrun simctl list -j > "$work/simulators.json"
python3 - "$work/simulators.json" > "$work/target" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    inventory = json.load(f)
runtimes = [r for r in inventory['runtimes'] if r['isAvailable'] and r['name'].startswith('iOS ')]
if not runtimes:
    sys.exit('No installed iOS simulator runtime')
runtime = max(runtimes, key=lambda r: tuple(map(int, r['version'].split('.'))))
phones = [t for t in runtime.get('supportedDeviceTypes', inventory['devicetypes']) if t['name'].startswith('iPhone')]
device = min(phones, key=lambda t: {'iPhone 16 Pro Max': 0, 'iPhone 17': 1}.get(t['name'], 2))
print(device['identifier'], runtime['identifier'])
PY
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
launch --gg-test-no-app-group --gg-test-main-queue
capture 3 private-03
capture 10 private-10
capture 25 private-25
stop_app
test -d "$private/telegram-data/logs/app-logs"
test -d "$private/telegram-data/accounts-metadata"
# Reopen the populated database, then run without any storage override.
launch --gg-test-no-app-group
capture 10 reopen
stop_app
launch
capture 12 default
stop_app
# Older replay artifacts do not have the main-queue probes or the setup dialog.
if [[ $# == 0 ]]; then
    xcrun simctl io "$udid" recordVideo --codec=h264 --force diagnostics/setup.mp4 > "$work/video.log" 2>&1 &
    record_pid=$!
    for _ in {1..30}; do
        if grep -q 'Recording started' "$work/video.log"; then break; fi
        sleep 0.1
    done
    launch --gg-test-no-app-group --gg-test-api-setup
    capture 9 setup
    stop_recording
    test -s diagnostics/setup.mp4
    stop_app
fi
sleep 2
kill "$stream_pid" 2>/dev/null || true
wait "$stream_pid" || true
stream_pid=""
grep -F '[org.ghostgram.app:Startup]' diagnostics/system.log > diagnostics/startup.log
cat diagnostics/startup.log
test "$(grep -Fc 'interface.authorization-presented' diagnostics/startup.log)" -ge 3
if grep -E 'ReportCrash.*Ghostgram|watchdog transgression' diagnostics/system.log; then exit 1; fi
for stage in storage.directory-failed scene.failure-visible storage.group-unavailable.using-private logger.pending logger.ready keychain.private.accessible passcode.configured ghostgram.ready storage.write-test-passed account-manager.ready shared-context.ready window.visible interface.authorization-presented; do
    grep -Fq "$stage" diagnostics/startup.log || { echo "Missing startup event $stage"; exit 1; }
done
if [[ $# == 0 ]]; then
    grep -Fq 'interface.main-queue-5s' diagnostics/startup.log
    grep -Fq 'interface.main-queue-20s' diagnostics/startup.log
    grep -Fq 'configuration.setup-required' diagnostics/startup.log
    "$work/check-screen" diagnostics/setup.png | tee -a diagnostics/smoke.txt
fi
# Allow a slow first frame. The settled UI must be visible in each scenario.
"$work/check-screen" diagnostics/{storage-error,private-10,private-25,reopen,default}.png | tee -a diagnostics/smoke.txt
