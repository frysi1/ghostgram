import Foundation
import Security
import os.log
import UIKit

/// Always available, including before TelegramCore.Logger and after a failed launch.
/// Only literal stage names are accepted. Never include paths, IDs, tokens or error text.
enum GGLaunchDiagnostics {
    private static let log = OSLog(subsystem: "org.ghostgram.app", category: "Startup")

    static func event(_ stage: StaticString, type: OSLogType = .default) {
        os_log("%{public}@", log: self.log, type: type, String(describing: stage))
    }

    static func checkPrivateKeychain(_ accessGroup: String?) -> Bool {
        guard let group = accessGroup, !group.isEmpty else {
            self.event("keychain.private.unresolved", type: .error)
            return false
        }
        // Read-only probe. No data or attributes are requested.
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccessGroup as String: group,
            kSecAttrService as String: "org.ghostgram.startup.probe",
            kSecAttrAccount as String: "probe"
        ]
        switch SecItemCopyMatching(query as CFDictionary, nil) {
        case errSecSuccess, errSecItemNotFound:
            self.event("keychain.private.accessible")
            return true
        case errSecMissingEntitlement:
            self.event("keychain.private.missing-entitlement", type: .error)
        case errSecInteractionNotAllowed:
            self.event("keychain.private.locked", type: .error)
        default:
            self.event("keychain.private.unavailable", type: .error)
        }
        return false
    }

    enum Failure {
        case identity, storage, keychain, passcode, write

        var message: String {
            switch self {
            case .identity:
                return "The application has no bundle identifier. Check the signing configuration."
            case .storage:
                return "Unable to prepare application storage. Check free space and data access, then reopen the app."
            case .keychain:
                return "Private Keychain access is unavailable. Unlock the device and reopen the app. If this persists, check the signing profile and application identifier."
            case .passcode:
                return "Unable to configure secure storage. Check the signing profile and reopen the app."
            case .write:
                return "The application cannot write to its data directory. Check available storage and reopen the app."
            }
        }
    }

    /// The window has no scene yet. A modal presented here would be invisible.
    @MainActor static func failureController(_ failure: Failure) -> UIViewController {
        let controller = UIViewController()
        controller.view.backgroundColor = .systemBackground
        let label = UILabel()
        label.textColor = .label
        label.font = .preferredFont(forTextStyle: .body)
        label.adjustsFontForContentSizeCategory = true
        label.numberOfLines = 0
        label.textAlignment = .center
        label.text = "Ghostgram\n\n" + failure.message
        label.translatesAutoresizingMaskIntoConstraints = false
        controller.view.addSubview(label)
        let guide = controller.view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            label.centerYAnchor.constraint(equalTo: guide.centerYAnchor),
            label.leadingAnchor.constraint(equalTo: guide.leadingAnchor, constant: 24),
            label.trailingAnchor.constraint(equalTo: guide.trailingAnchor, constant: -24)
        ])
        return controller
    }
}
