#!/bin/bash
# Keep the release and simulator paths on the same patches, independently testable without Xcode.
set -euo pipefail
cd "$(dirname "$0")/.."

apply_patch() {
    local dir="$1" patch="$PWD/build-system/GGPatches/$2"
    # git -C in an uninitialized submodule otherwise falls back to the parent repository.
    if [[ ! -e "$dir/.git" ]]; then
        echo "Missing submodule: $dir" >&2
        exit 1
    fi
    if git -C "$dir" apply --check "$patch" 2>/dev/null; then
        git -C "$dir" apply "$patch"
        echo "Patched $dir"
    fi
    # Covers both an already patched checkout and the postcondition after applying.
    if ! git -C "$dir" apply --reverse --check "$patch"; then
        echo "Patch verification failed for $dir: $patch" >&2
        exit 1
    fi
}

apply_patch build-system/bazel-rules/rules_apple rules_apple-strip-shell-env.patch
apply_patch submodules/TgVoipWebrtc/tgcalls tgcalls-call-camera-masks.patch
# Only an explicitly unsigned device package may omit both profile and signature.
if [[ "${GG_UNSIGNED_DEVICE:-0}" == 1 ]]; then
    apply_patch build-system/bazel-rules/rules_apple rules_apple-unsigned-device.patch
fi
