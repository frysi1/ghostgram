#if targetEnvironment(simulator)
import Foundation
import GGCore
import GGFeaturesShared

// Only runs on the disposable simulator created by GGLaunchSmoke.sh. Exercise the
// real store after migrations, then read back the values in a different process.
func ggCheckPortSettings(usesPrivateContainer: Bool) {
    guard usesPrivateContainer, CommandLine.arguments.contains("--gg-test-no-app-group"),
          ProcessInfo.processInfo.environment["GG_DISPOSABLE_SIMULATOR"] == "1" else {
        return
    }

    let attribution = GGMessagesSettings.forwardAttribution
    let extra = GGExtrasSettings.extraMuteDurations
    let presets: [Int32] = [3600, 28800, 86400, 604800]
    let expanded: [Int32] = [3600, 14400, 28800, 86400, 604800]
    let optIns = [GGMessagesSettings.copyProtectionBypass, GGMessagesSettings.screenshotBypass,
                  GGMessagesSettings.keepSelfDestructingMedia, GGMessagesSettings.contentRestrictionsBypass]
    guard optIns.allSatisfy({ !$0.value }) && !GGMessagesPolicy.bypassesCopyProtection else {
        GGLaunchDiagnostics.event("settings.original-defaults-failed", type: .error)
        return
    }
    if CommandLine.arguments.contains("--gg-write-settings") {
        guard !attribution.value, extra.value, GGExtrasPolicy.muteIntervals(presets) == expanded else {
            GGLaunchDiagnostics.event("settings.initial-values-failed", type: .error)
            return
        }
        attribution.set(true)
        extra.set(false)
        GGSettingsStore.shared.flush()
        if attribution.value && GGExtrasPolicy.muteIntervals(presets) == presets {
            GGLaunchDiagnostics.event("settings.changed")
        }
    } else if CommandLine.arguments.contains("--gg-read-settings") {
        guard attribution.value, !extra.value, GGExtrasPolicy.muteIntervals(presets) == presets else {
            GGLaunchDiagnostics.event("settings.reload-failed", type: .error)
            return
        }
        GGLaunchDiagnostics.event("settings.reloaded")
        attribution.reset()
        extra.reset()
        GGSettingsStore.shared.flush()
        if !attribution.value && GGExtrasPolicy.muteIntervals(presets) == expanded {
            GGLaunchDiagnostics.event("settings.reset")
        }
    }
}
#endif
