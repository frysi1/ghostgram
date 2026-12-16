# Ghostgram iOS 13.5 from GitHub Actions

The rollback commit is `3d21282cdfde03d8f0abf18cb98a35954b87b256`.

## Hosted builds from an iPhone

Use Safari and sign in to [the fork](https://github.com/frysi1/ghostgram).
Select **Actions → [Ghostgram iOS](https://github.com/frysi1/ghostgram/actions/workflows/build.yml) → Run workflow → fix/black-screen**.
Select **27.1**, leave **replay_simulator** empty and leave **personal_api** off
for a public IPA. GitHub sometimes displays the name and input form from the
default branch. Select the branch before starting the run. Do not select main.
If Actions is disabled, check the repository's [Actions settings](https://github.com/frysi1/ghostgram/settings/actions)
and any account warning on the Actions page. A workflow marked active can
still be blocked by a repository or account restriction.

The [xcode-27 runner](https://github.com/actions/runner-images/blob/main/images/macos/xcode-27-arm64-Readme.md)
uses Apple Silicon. The workflow selects Xcode 27.1, verifies macOS 27 and
keeps the project's Bazel 9.2.0 binary and digest check. Only the optional
26.6 compatibility experiment uses Make.py's Xcode override.

1. SDK checks cover both iOS platforms, Metal, storage and API validation.
2. Build Xray and the full Telegram/Telegram target for the arm64 simulator.
   The simulator always uses public mode and a fresh disposable iPhone.
   Test a blocked storage directory, a missing group, a database reopen,
   default launch and the API setup action. Check the process, main queue,
   OSLog events and the rendered labels using Vision. Retain the screenshots,
   setup recording, filtered system log and reports in diagnostics-simulator.
   A replay uses an earlier manual run ID from the same branch and checks
   that binary only. It never unlocks a device build.
3. Only a successful simulator run unlocks release_arm64. The device job uses
   the profile-free rules_apple patch. It verifies the bundle, executables,
   iOS platform, extensions, resources, Xray and permissions, retaining the
   smaller of the original and losslessly recompressed packages. Read the
   byte count and SHA-256 of the **inner IPA** in the run summary or
   diagnostics-device/ipa.json. Application artifacts expire in seven days.
   Launch and packaging diagnostics expire in 30 days.

### Telegram credentials and installation

Create your own API application at [my.telegram.org/apps](https://my.telegram.org/apps).
Use the numeric API ID and 32 hexadecimal characters from that application.
Never send a login code, API Hash, signing key or password to a chat or issue.

**Public mode** uses no personal build secrets. Download Ghostgram-unsigned.ipa
from the successful device job, save it in Files and import it into your
trusted signing application. Use your own valid certificate and matching
profile for the app and each included extension. Preserve the bundle ID
org.ghostgram.app and use the same signing identity on updates. Match the
application identifier and Keychain prefix to the profile. Use the group
group.org.ghostgram.app only if the profiles authorize it. A private fallback
permits main-app storage without a group. Extensions cannot share that data.
Changing the group, signing team or bundle ID can expose a different account
store. Do not remove the previous installation as a troubleshooting step.

After installation, tap **Start Messaging**, enter your credentials locally
and tap **Save**. Close Ghostgram from the app switcher and reopen it before
login. A long press on the welcome button reopens setup. The private Keychain
item is device-only. Local credentials apply to the main app. Telegram still
needs to validate the credentials and authorize the account.

**Personal mode** also configures the extension binaries. On the iPhone,
open [Settings → Secrets and variables → Actions](https://github.com/frysi1/ghostgram/settings/secrets/actions)
and use **New repository secret** three times. Add TELEGRAM_API_ID,
TELEGRAM_API_HASH and a unique password in GG_IPA_PASSWORD. Generate at
least 20 random printable ASCII characters without spaces, at most 128.
Store it in a password manager. Only run reviewed commits with personal_api
checked. Missing or malformed inputs stop the job. Raw private compiler
output stays on the ephemeral runner. The device artifact is an AES-256
encrypted Ghostgram-private.zip. Open it locally with an AES ZIP reader,
then sign the extracted IPA as above. The decrypted IPA contains recoverable
API credentials. Do not redistribute it or upload it to a signing website.
This mode does not require Apple secrets in Actions.

## Pull request announcements

The default is a preview. Automatic posting requires a same-repository PR,
`TELEGRAM_PR_NOTIFICATIONS=true`, a `TELEGRAM_CHAT_ID` repository variable
and a `TELEGRAM_BOT_TOKEN` secret. Maintainers can preview a PR by number
using the notification workflow with **dry_run** enabled. A change to this
branch alone cannot replace the default branch's event trigger.

## Existing signed builds on other branches

The older signed workflow is independent of the hosted path above.
These notes apply only to maintainers with existing signing infrastructure.

1. Verify the selected Xcode 27.1 and SDKs, Metal tools, Python 3, Git and
   Apple Silicon macOS 27 host. Go comes from the VLESS go.mod.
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
