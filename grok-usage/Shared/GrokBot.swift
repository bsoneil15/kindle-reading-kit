import Foundation

struct GrokBotMeter: Codable, Equatable {
    var usedPercent: Double
    var periodStart: Date?
    var periodEnd: Date?
    var planLabel: String
    var onDemandEnabled: Bool
}

enum GrokBotError: Error, Equatable {
    case signedOut
    case locked
    case unreadable
}

enum GrokBotSecrets {
    static func accessTokenField(from data: Data) throws -> String {
        let root = try JSONSerialization.jsonObject(with: data)
        guard let dict = root as? [String: Any] else { throw GrokBotError.unreadable }
        let accounts = try accountsObject(dict["cursor-accounts"])
        guard let active = accounts["active"] as? String,
              let entries = accounts["accounts"] as? [String: Any],
              let entry = entries[active] as? [String: Any],
              let token = entry["cursor-access-token"] as? String,
              !token.isEmpty else {
            throw GrokBotError.signedOut
        }
        return token
    }

    private static func accountsObject(_ value: Any?) throws -> [String: Any] {
        if let object = value as? [String: Any] { return object }
        if let raw = value as? String,
           let data = raw.data(using: .utf8),
           let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] {
            return object
        }
        throw GrokBotError.signedOut
    }
}

enum GrokBotDecode {
    static func meter(from data: Data) -> GrokBotMeter? {
        guard let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            return nil
        }
        if object["usesPooledEnterpriseAllowance"] as? Bool == true {
            return nil
        }
        if object["hasNonZeroIncludedLimit"] as? Bool == false {
            return nil
        }
        guard let used = number(object["usagePercent"]) else { return nil }
        let onDemand = (object["onDemandSettings"] as? [String: Any])?["enabled"] as? Bool ?? false
        let plan = (object["grokPlanLabel"] as? String).flatMap { $0.isEmpty ? nil : $0 } ?? "Grok Bot"
        return GrokBotMeter(
            usedPercent: used,
            periodStart: (object["currentPeriodStart"] as? String).flatMap(GrokDate.parse),
            periodEnd: (object["nextResetTimestampUtc"] as? String).flatMap(GrokDate.parse),
            planLabel: plan,
            onDemandEnabled: onDemand
        )
    }

    static func number(_ value: Any?) -> Double? {
        if let value = value as? Double { return value }
        if let value = value as? Int { return Double(value) }
        if let value = value as? NSNumber { return value.doubleValue }
        return nil
    }
}
