import AccountContext
import Display
import GGCore
import SwiftSignalKit

/// The app registers the subscription proxy screen at launch. SettingsUI must not
/// depend on GGVless, and the logged-out proxy picker has no account to open it for.
public struct GGProxySettingsEntry {
    public static let providers = GGHookPoint<GGProxySettingsEntry>("settings.subscriptionProxy")

    public let status: Signal<String, NoError>
    public let makeScreen: (AccountContext) -> ViewController

    public init(status: Signal<String, NoError>, makeScreen: @escaping (AccountContext) -> ViewController) {
        self.status = status
        self.makeScreen = makeScreen
    }
}
