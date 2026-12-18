import Foundation

struct ProductShare: Codable, Equatable, Identifiable {
    var name: String
    var percent: Double
    var id: String { name }
}

struct UsageSample: Codable, Equatable {
    var at: Date
    var usedPercent: Double
}

struct UsageSnapshot: Codable, Equatable {
    var fetchedAt: Date
    var usedPercent: Double?
    var periodStart: Date?
    var periodEnd: Date?
    var periodLabel: String
    var products: [ProductShare]
    var monthlyUsedCents: Int? = nil
    var monthlyLimitCents: Int? = nil
    var onDemandUsedCents: Int? = nil
    var onDemandCapCents: Int? = nil
    var samples: [UsageSample]
    var grokBot: GrokBotMeter? = nil
    var grokBotNote: String? = nil
    var error: String? = nil

    var hasReading: Bool {
        usedPercent != nil && periodStart != nil && periodEnd != nil
    }

    static let previewNow = GrokDate.parse("2026-12-18T16:50:00Z") ?? Date(timeIntervalSince1970: 1_797_595_800)

    static let preview = UsageSnapshot(
        fetchedAt: previewNow,
        usedPercent: 62,
        periodStart: GrokDate.parse("2026-12-12T15:46:00Z"),
        periodEnd: GrokDate.parse("2026-12-19T15:46:00Z"),
        periodLabel: "Weekly",
        products: [
            ProductShare(name: "Build", percent: 41),
            ProductShare(name: "Chat", percent: 15),
            ProductShare(name: "API", percent: 6),
            ProductShare(name: "Imagine", percent: 0),
            ProductShare(name: "Tasks", percent: 0),
            ProductShare(name: "App Builder", percent: 0),
        ],
        monthlyUsedCents: 2931,
        monthlyLimitCents: 15000,
        onDemandUsedCents: nil,
        onDemandCapCents: nil,
        samples: [
            UsageSample(at: GrokDate.parse("2026-12-12T15:46:00Z") ?? previewNow, usedPercent: 2),
            UsageSample(at: GrokDate.parse("2026-12-13T15:46:00Z") ?? previewNow, usedPercent: 11),
            UsageSample(at: GrokDate.parse("2026-12-14T15:46:00Z") ?? previewNow, usedPercent: 22),
            UsageSample(at: GrokDate.parse("2026-12-15T15:46:00Z") ?? previewNow, usedPercent: 34),
            UsageSample(at: GrokDate.parse("2026-12-16T15:46:00Z") ?? previewNow, usedPercent: 44),
            UsageSample(at: GrokDate.parse("2026-12-17T15:46:00Z") ?? previewNow, usedPercent: 53),
            UsageSample(at: GrokDate.parse("2026-12-18T15:46:00Z") ?? previewNow, usedPercent: 61),
            UsageSample(at: previewNow, usedPercent: 62),
        ],
        grokBot: GrokBotMeter(
            usedPercent: 28,
            periodStart: GrokDate.parse("2026-12-14T15:46:00Z"),
            periodEnd: GrokDate.parse("2026-12-21T15:46:00Z"),
            planLabel: "Grok Bot",
            onDemandEnabled: false
        ),
        error: nil
    )

    static let signedOut = UsageSnapshot(
        fetchedAt: Date(timeIntervalSince1970: 0),
        usedPercent: nil,
        periodStart: nil,
        periodEnd: nil,
        periodLabel: "Weekly",
        products: [],
        monthlyUsedCents: nil,
        monthlyLimitCents: nil,
        onDemandUsedCents: nil,
        onDemandCapCents: nil,
        samples: [],
        error: "Run grok login in Terminal. This app reads ~/.grok/auth.json on this Mac."
    )

    func incorporating(_ previous: UsageSnapshot?) -> UsageSnapshot {
        var next = self
        let start = periodStart
        let end = periodEnd
        var kept = (previous?.samples ?? []).filter { sample in
            guard let start, let end else { return false }
            return sample.at >= start && sample.at <= end
        }
        if let used = usedPercent {
            if let last = kept.last {
                let age = fetchedAt.timeIntervalSince(last.at)
                if age >= 3600 || abs(last.usedPercent - used) >= 1 {
                    kept.append(UsageSample(at: fetchedAt, usedPercent: used))
                }
            } else {
                kept.append(UsageSample(at: fetchedAt, usedPercent: used))
            }
        }
        if kept.count > 200 {
            kept = Array(kept.suffix(200))
        }
        next.samples = kept
        if error == nil {
            next.error = nil
        }
        return next
    }
}

enum UsageFormat {
    static func percent(_ value: Double) -> String {
        if abs(value - value.rounded()) < 0.05 {
            return "\(Int(value.rounded()))%"
        }
        return String(format: "%.1f%%", value)
    }

    static func dollars(cents: Int) -> String {
        if cents % 100 == 0 {
            return "$\(cents / 100)"
        }
        return String(format: "$%.2f", Double(cents) / 100)
    }
}

enum BillingDecode {
    static func snapshot(credits data: Data, monthly monthlyData: Data?, now: Date) throws -> UsageSnapshot {
        let credits = try config(from: data)
        let monthly = try monthlyData.map { try config(from: $0) }
        return snapshot(credits: credits, monthly: monthly, now: now)
    }

    static func snapshot(credits: BillingConfig, monthly: BillingConfig?, now: Date) -> UsageSnapshot {
        let period = credits.currentPeriod
        let start = period?.start.flatMap(GrokDate.parse)
            ?? credits.billingPeriodStart.flatMap(GrokDate.parse)
            ?? monthly?.billingPeriodStart.flatMap(GrokDate.parse)
        let end = period?.end.flatMap(GrokDate.parse)
            ?? credits.billingPeriodEnd.flatMap(GrokDate.parse)
            ?? monthly?.billingPeriodEnd.flatMap(GrokDate.parse)
        let label = periodLabel(type: period?.type, start: start, end: end)

        let summedProducts = productShares(credits.productUsage ?? [])
        let used: Double?
        if let direct = credits.creditUsagePercent {
            used = direct
        } else if start != nil, end != nil {
            used = summedProducts.isEmpty ? 0 : summedProducts.reduce(0) { $0 + $1.percent }
        } else {
            used = nil
        }

        let monthlyUsed = monthly?.used?.cents ?? credits.used?.cents
        let monthlyLimit = monthly?.monthlyLimit?.cents ?? credits.monthlyLimit?.cents
        let onDemandCap = monthly?.onDemandCap?.cents ?? credits.onDemandCap?.cents
        let onDemandUsed = monthly?.onDemandUsed?.cents ?? credits.onDemandUsed?.cents
        let showOnDemand = (onDemandCap ?? 0) > 0

        var error: String?
        if used == nil || start == nil || end == nil {
            error = "Grok billing had no usage period."
        }

        return UsageSnapshot(
            fetchedAt: now,
            usedPercent: used,
            periodStart: start,
            periodEnd: end,
            periodLabel: label,
            products: summedProducts,
            monthlyUsedCents: monthlyUsed,
            monthlyLimitCents: monthlyLimit,
            onDemandUsedCents: showOnDemand ? onDemandUsed : nil,
            onDemandCapCents: showOnDemand ? onDemandCap : nil,
            samples: [],
            error: error
        )
    }

    static func productLabel(_ raw: String) -> String {
        let folded = raw.uppercased().replacingOccurrences(of: "-", with: "_")
        if folded.contains("APPBUILDER") || folded.contains("APP_BUILDER") { return "App Builder" }
        if folded.contains("IMAGINE") { return "Imagine" }
        if folded.contains("TASK") { return "Tasks" }
        if folded.contains("BUILD") { return "Build" }
        if folded.contains("CHAT") { return "Chat" }
        if folded == "API" || folded.hasSuffix("_API") || folded.contains("GROKAPI") { return "API" }
        if folded.contains("BOT") { return "Grok Bot" }
        var stripped = raw.replacingOccurrences(of: "PRODUCT_", with: "")
        if stripped.uppercased().hasPrefix("GROK"), stripped.count > 4 {
            stripped = String(stripped.dropFirst(4))
        }
        let cleaned = stripped.replacingOccurrences(of: "_", with: " ").trimmingCharacters(in: .whitespaces)
        return cleaned.isEmpty ? raw : cleaned.capitalized
    }

    static let alwaysShown = ["Build", "Chat", "API", "Imagine", "Tasks", "App Builder"]

    private static func productShares(_ products: [BillingProduct]) -> [ProductShare] {
        var buckets = Dictionary(uniqueKeysWithValues: alwaysShown.map { ($0, 0.0) })
        for product in products {
            let name = productLabel(product.product)
            guard !name.isEmpty else { continue }
            buckets[name, default: 0] += product.usagePercent ?? 0
        }
        return buckets
            .map { ProductShare(name: $0.key, percent: $0.value) }
            .sorted { lhs, rhs in
                let left = productRank(lhs.name)
                let right = productRank(rhs.name)
                if left != right { return left < right }
                return lhs.name < rhs.name
            }
    }

    private static func productRank(_ name: String) -> Int {
        switch name {
        case "Build": return 0
        case "Chat": return 1
        case "API": return 2
        case "Imagine": return 3
        case "Tasks": return 4
        case "App Builder": return 5
        case "Grok Bot": return 6
        default: return 7
        }
    }

    private static func periodLabel(type: String?, start: Date?, end: Date?) -> String {
        let folded = type?.uppercased() ?? ""
        if folded.contains("WEEK") { return "Weekly" }
        if folded.contains("MONTH") { return "Monthly" }
        if let start, let end {
            let days = end.timeIntervalSince(start) / 86_400
            if days < 10 { return "Weekly" }
            if days < 40 { return "Monthly" }
        }
        return "Period"
    }

    private static func config(from data: Data) throws -> BillingConfig {
        let decoder = JSONDecoder()
        if let envelope = try? decoder.decode(BillingEnvelope.self, from: data), let config = envelope.config {
            return config
        }
        return try decoder.decode(BillingConfig.self, from: data)
    }
}

struct BillingEnvelope: Decodable {
    var config: BillingConfig?
}

struct BillingConfig: Decodable {
    var creditUsagePercent: Double?
    var currentPeriod: BillingPeriod?
    var productUsage: [BillingProduct]?
    var monthlyLimit: CentValue?
    var used: CentValue?
    var onDemandCap: CentValue?
    var onDemandUsed: CentValue?
    var billingPeriodStart: String?
    var billingPeriodEnd: String?
}

struct BillingPeriod: Decodable {
    var type: String?
    var start: String?
    var end: String?
}

struct BillingProduct: Decodable {
    var product: String
    var usagePercent: Double?
}

struct CentValue: Decodable {
    var cents: Int

    private enum CodingKeys: String, CodingKey {
        case val
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        if let int = try? container.decode(Int.self, forKey: .val) {
            cents = int
            return
        }
        if let double = try? container.decode(Double.self, forKey: .val) {
            cents = Int(double.rounded())
            return
        }
        if let string = try? container.decode(String.self, forKey: .val), let int = Int(string) {
            cents = int
            return
        }
        throw DecodingError.dataCorruptedError(
            forKey: .val,
            in: container,
            debugDescription: "Expected a cent amount."
        )
    }
}
