import Foundation

/// Only the main application can use private storage. Extensions must never open a
/// second copy of an account in their own sandbox when their App Group is missing.
struct GGLaunchStorage {
    let baseURL: URL
    let sharedIdentifier: String?

    enum Failure: Error {
        case missingBundleIdentifier
        case missingApplicationSupport
    }

    static func resolve(bundleIdentifier: String?, groupURL: (String) -> URL?, applicationSupport: () throws -> URL?) throws -> GGLaunchStorage {
        guard let id = bundleIdentifier, !id.isEmpty else {
            throw Failure.missingBundleIdentifier
        }
        let group = "group." + id
        if let url = groupURL(group) {
            return GGLaunchStorage(baseURL: url, sharedIdentifier: group)
        }
        guard let support = try applicationSupport() else {
            throw Failure.missingApplicationSupport
        }
        // Never use Application Support itself as a Telegram root. App Group upgrades
        // remove directories they don't recognize. Do not copy or migrate group data.
        let url = support.appendingPathComponent("GhostgramPrivate", isDirectory: true)
        return GGLaunchStorage(baseURL: url, sharedIdentifier: nil)
    }

    func prepare(rootPath: String, fileManager: FileManager = .default) throws {
        // The database key is written synchronously, before any asynchronous upgrade.
        try fileManager.createDirectory(atPath: rootPath, withIntermediateDirectories: true)
        if self.sharedIdentifier == nil {
            var url = self.baseURL
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try url.setResourceValues(values)
        }
        try fileManager.createDirectory(atPath: rootPath + "/logs/app-logs", withIntermediateDirectories: true)
    }
}
