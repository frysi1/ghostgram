#!/bin/bash
# For a disposable, trusted Actions runner only. Never copy a private key into the checkout.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
: "${GG_SIGNING_DIR:?Mount signing inputs outside the checkout on the ephemeral runner}"
: "${GG_CONFIG_JSON:?Set GG_CONFIG_JSON in the ghostgram-ios environment}"
: "${RUNNER_TEMP:?Missing Actions temporary directory}"
: "${GITHUB_RUN_NUMBER:?Missing Actions run number}"
mode="${GG_MODE:-release}"
offset="${GG_OFFSET:-0}"
[[ "$mode" == simulator || "$mode" == release ]] || { echo "Invalid GG_BUILD_MODE" >&2; exit 1; }
[[ "$offset" =~ ^[0-9]+$ && "$GITHUB_RUN_NUMBER" =~ ^[1-9][0-9]*$ ]] || exit 1
[[ "$GG_SIGNING_DIR" == /* && -d "$GG_SIGNING_DIR/profiles" ]] || exit 1
config=build-system/ghostgram-configuration.json
signing=build-system/ghostgram-codesigning
for path in "$config" "$signing" build-output/ipa/Ghostgram.ipa; do
    if [[ -e "$path" || -L "$path" ]]; then
        echo "Expected a clean checkout: $path already exists" >&2
        exit 1
    fi
done

work="$(mktemp -d "$RUNNER_TEMP/ghostgram.XXXXXXXX")"
keychain="$work/signing.keychain-db"
original=()
cleanup() {
    if [[ -f "$keychain" ]]; then
        if (( ${#original[@]} )); then
            security list-keychains -d user -s "${original[@]}" || true
        fi
        security delete-keychain "$keychain" || true
    fi
    rm -f "$config" "$signing/profiles"
    rmdir "$signing/certs" "$signing" 2>/dev/null || true
    rm -rf "$work"
}
trap cleanup EXIT
mkdir -p "$signing/certs"
ln -s "$GG_SIGNING_DIR/profiles" "$signing/profiles"
printf '%s\n' "$GG_CONFIG_JSON" > "$config"
unset GG_CONFIG_JSON
python3 - "$config" <<'PYTHON'
import json, sys
with open(sys.argv[1]) as source:
    config = json.load(source)
for field in ("api_id", "api_hash", "team_id", "bundle_id"):
    value = str(config.get(field) or "")
    if not value or value.startswith("<") or len(value.splitlines()) != 1 or value != value.strip():
        sys.exit("Invalid or missing " + field)
    if field != "bundle_id":
        print("::add-mask::" + value)
PYTHON
export GG_BUILD_LOG="$work/build.log"
unset GG_PATCHES_ONLY GG_CODESIGN
core=Ghostgram/Features/Vless/Core

if [[ "$mode" == simulator ]]; then
    unset GG_P12_PASSWORD
    "$core/build-core.sh" --simulator
    build-system/GGBuild.sh
    python3 build-system/Make/Make.py --cacheDir "$HOME/telegram-bazel-cache" test \
        --configurationPath "$config" --codesigningInformationPath "$signing" \
        --target //Ghostgram/... \
        --target //submodules/TelegramUI/Components/PeerInfo/ProfileModel:ProfileModelTests \
        --target //submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend:ChatHistoryListViewBackendTests
    exit 0
fi

[[ -s "$GG_SIGNING_DIR/distribution.p12" ]] || { echo "Missing distribution.p12" >&2; exit 1; }
while IFS= read -r item; do
    original+=("$item")
done < <(security list-keychains -d user | sed -E 's/^[[:space:]]*"//; s/"$//')
(( ${#original[@]} > 0 )) || exit 1
password="$(openssl rand -hex 32)"
security create-keychain -p "$password" "$keychain"
security set-keychain-settings -lut 21600 "$keychain"
security unlock-keychain -p "$password" "$keychain"
security import "$GG_SIGNING_DIR/distribution.p12" -k "$keychain" -P "${GG_P12_PASSWORD:-}" -T /usr/bin/codesign -T /usr/bin/security
unset GG_P12_PASSWORD
security import build-system/AppleWWDRCAG3.cer -k "$keychain"
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k "$password" "$keychain" >/dev/null
unset password
security list-keychains -d user -s "$keychain" "${original[@]}"
security find-identity -v -p codesigning "$keychain" | grep 'Apple Distribution:'
"$core/build-core.sh"
build-system/GGBuildRelease.sh "$((10#$offset + GITHUB_RUN_NUMBER))"

ipa=build-output/ipa/Ghostgram.ipa
test -s "$ipa"
unzip -q "$ipa" 'Payload/*' -d "$work"
apps=("$work"/Payload/*.app)
[[ ${#apps[@]} == 1 && -d "${apps[0]}" ]]
app="${apps[0]}"
# verify-core.sh intentionally allows builds without the optional framework. CI requires it.
test -s "$app/Frameworks/GGXrayCore.framework/GGXrayCore"
"$core/verify-core.sh" "$app"
codesign --verify --deep --strict --verbose=2 "$app"
test "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")" = "$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bundle_id"])' "$config")"
