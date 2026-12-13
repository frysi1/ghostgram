import Foundation

@main
struct GGLaunchStorageTests {
    static func main() throws {
        let fm = FileManager.default
        let temp = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: temp, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: temp) }
        let group = temp.appendingPathComponent("Shared", isDirectory: true)
        let support = temp.appendingPathComponent("Support", isDirectory: true)
        let normal = try GGLaunchStorage.resolve(bundleIdentifier: "org.ghostgram.app", groupURL: {
            precondition($0 == "group.org.ghostgram.app")
            return group
        }, applicationSupport: { fatalError("A valid App Group must take priority") })
        precondition(normal.baseURL == group && normal.sharedIdentifier == "group.org.ghostgram.app")
        let path = normal.baseURL.appendingPathComponent("telegram-data")
        try normal.prepare(rootPath: path.path)
        let sentinel = path.appendingPathComponent("existing")
        try Data([0x42]).write(to: sentinel)

        let privateStore = try GGLaunchStorage.resolve(bundleIdentifier: "com.example.resigned", groupURL: {
            precondition($0 == "group.com.example.resigned")
            return nil
        }, applicationSupport: { support })
        precondition(privateStore.sharedIdentifier == nil)
        precondition(privateStore.baseURL == support.appendingPathComponent("GhostgramPrivate", isDirectory: true))
        let local = privateStore.baseURL.appendingPathComponent("telegram-data")
        try privateStore.prepare(rootPath: local.path)
        precondition(fm.fileExists(atPath: local.appendingPathComponent("logs/app-logs").path))
        let localFile = local.appendingPathComponent("existing")
        try Data([0x99]).write(to: localFile)
        try privateStore.prepare(rootPath: local.path)
        let preserved = try Data(contentsOf: localFile)
        let shared = try Data(contentsOf: sentinel)
        precondition(preserved == Data([0x99]) && shared == Data([0x42]))

        for id: String? in [nil, ""] {
            do {
                _ = try GGLaunchStorage.resolve(bundleIdentifier: id, groupURL: { _ in nil }, applicationSupport: { support })
                fatalError("Invalid bundle identifier accepted")
            } catch GGLaunchStorage.Failure.missingBundleIdentifier {}
        }
        do {
            _ = try GGLaunchStorage.resolve(bundleIdentifier: "org.ghostgram.app", groupURL: { _ in nil }, applicationSupport: { nil })
            fatalError("A missing sandbox must be reported")
        } catch GGLaunchStorage.Failure.missingApplicationSupport {}
        do {
            try privateStore.prepare(rootPath: localFile.path)
            fatalError("Storage initialization swallowed an error")
        } catch {}
        print("Shared and private paths, isolation, relaunch, identity and storage failures passed")
    }
}
