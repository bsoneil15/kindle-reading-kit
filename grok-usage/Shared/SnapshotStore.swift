import Foundation

enum SnapshotStore {
    static let appGroupID = "group.com.grokusage.shared"
    static let fileName = "usage.json"

    static func appGroupURL() -> URL? {
        FileManager.default
            .containerURL(forSecurityApplicationGroupIdentifier: appGroupID)?
            .appendingPathComponent(fileName)
    }

    static func fallbackURL() -> URL {
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true)
        return base.appendingPathComponent("GrokUsage", isDirectory: true).appendingPathComponent(fileName)
    }

    static func fileURL() -> URL {
        appGroupURL() ?? fallbackURL()
    }

    static func load(from url: URL? = nil) -> UsageSnapshot? {
        let target = url ?? fileURL()
        guard let data = try? Data(contentsOf: target) else { return nil }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try? decoder.decode(UsageSnapshot.self, from: data)
    }

    static func save(_ snapshot: UsageSnapshot, to url: URL? = nil) throws {
        let target = url ?? fileURL()
        let directory = target.deletingLastPathComponent()
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try encoder.encode(snapshot)
        try data.write(to: target, options: .atomic)
    }
}
