# Ghostgram iOS 13.5 from GitHub Actions

The rollback commit is `3d21282cdfde03d8f0abf18cb98a35954b87b256`.

## Hosted builds from an iPhone

In Safari open [Actions → CI](https://github.com/frysi1/ghostgram/actions/workflows/build.yml),
tap **Run workflow** and select **build/xcode-26-compat**. The workflow at that
ref calls `hosted-ios.yml`. You can also use **Re-run all jobs** on a hosted
run. The signed workflow below is separate.

The default [xcode-27 image](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md)
runs on Apple Silicon. The workflow selects Xcode 27.1, verifies the macOS
major version and keeps the project's Bazel 9.2.0 binary and SHA-256 check.
Manual dispatch accepts `xcode=26.6` to use `macos-26` for the experiment.
Only that path uses Make.py's Xcode override. Use `device_only=true` to
retry the IPA after a successful simulator run. Only this unsigned device
job applies the rules_apple patch for profile-free app and extension bundles.
Normal signing still requires provisioning profiles.

The SDK job probes Swift API availability on both platforms. SDK 26.5 lacks
the iOS 27.1 reserved regions and the SIM authorization APIs. Builds against
that SDK use the existing layout fallback and screen broadcast extension.
The internal SIM diagnostic explains which SDK is needed. The simulator
build compiles Xray and the full `Telegram/Telegram` target. A successful
simulator package unlocks a fresh device job for an unsigned debug IPA.
Diagnostic files are retained for seven days. Only `Ghostgram-simulator`
and `Ghostgram-device` artifacts contain application packages.

Hosted jobs use no signing secrets. Their test configuration has no usable
Telegram API credentials and cannot authenticate users. The simulator
archive is for arm64 simulators. An unsigned IPA needs provisioning and
signing before installation on an iPhone.

## Pull request announcements

The default is a preview. Automatic posting requires a same-repository PR,
`TELEGRAM_PR_NOTIFICATIONS=true`, a `TELEGRAM_CHAT_ID` repository variable
and a `TELEGRAM_BOT_TOKEN` secret. Maintainers can preview a PR by number
using the notification workflow with **dry_run** enabled. A change to this
branch alone cannot replace the default branch's event trigger.

## Optional signed builds on a private runner

1. Enable Actions on your fork. Use a disposable Apple Silicon Mac (for example
   a dedicated MacStadium Mac running an isolated macOS VM) with macOS 27,
   Xcode 27.1 selected via xcode-select, matching SDKs, Metal tools, Python 3,
   Git and adequate free disk. Confirm versions with the provider before renting.
   For simulator tests install the iPhone 17 / iOS 26.5 runtime required by
   ProfileModel and ChatHistoryListViewBackend. Go comes from the VLESS go.mod.
2. Register a current ephemeral self-hosted GitHub Actions runner with default
   labels and a unique custom label. Store the custom label in the **repository**
   variable `GG_MACOS_RUNNER`. Do not set this to a hosted image name.
   Protect the `ghostgram-ios` environment with trusted reviewers and branch
   restrictions. Only allow reviewed workflows and commits to run on this Mac.
   Prefer a runner group restricted to the trusted workflow. Never expose a
   persistent signing host or mounted keys to public PR jobs. Provision signing
   inputs only for an approved job and destroy the VM after every job.
3. Set environment secret `GG_CONFIG_JSON` to a filled copy of
   `build-system/ghostgram-configuration.example.json` with your own Telegram
   API credentials and Apple identifiers. Mount a private directory outside the
   checkout and set the runner environment variable `GG_SIGNING_DIR` to its
   absolute path. Its `profiles/` folder must include matching .mobileprovision
   files for the app and enabled extensions, with Push and App Group entitlements
   as applicable. Even simulator builds require a matching app profile with APS.
   For release also mount `distribution.p12` in that directory and set the
   environment secret `GG_P12_PASSWORD` if protected. Use an Apple Distribution
   identity and matching App Store profiles. Do not mix development and release
   profiles for the same identifier. No key belongs in Git or a workflow artifact.
4. Set repository variable `GG_BUILD_MODE` to `simulator` for GGBuild.sh and
   Bazel tests, or `release` (default) for GGBuildRelease.sh. Both include Xray.
   Optional decimal `GG_BUILD_OFFSET` is added to the workflow run number.
   A rerun reuses the number. Start a new run for a new build.

## Start a signed build from an iPhone

In Safari open the fork's Actions tab, select the build workflow, tap **Run
workflow**, select **stabilization/13.5** and review the commit before approving
the environment. GitHub requires workflow_dispatch on the default branch. The
upstream snapshot already declares it in build.yml under the old name **CI**.
Do not select main while it still has the old workflow.

A successful release uploads only Ghostgram.ipa for three days. Anyone with
read access to the repository may be able to download it. Use private
infrastructure for non-public distributions. The workflow never publishes a
release or submits to Apple. A distribution IPA requires an appropriate
distribution channel (for example TestFlight after an App Store Connect upload).
GGUploadTestFlight.sh still checks the original bundle ID. Review it and the
communication notification entitlements in Telegram/BUILD before changing IDs.
