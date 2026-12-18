import Foundation

enum PaceStatus: String, Equatable {
    case ahead
    case even
    case behind
    case warmingUp
    case capped
    case ended
}

struct PaceReading: Equatable {
    var status: PaceStatus
    var usedPercent: Double
    var elapsedPercent: Double
    var deltaPoints: Double
    var projectedEndPercent: Double?
    var hoursUntilReset: Double
    var hoursUntilCap: Double?
    var pointsLabel: String
    var summary: String

    var paceColorName: String {
        switch status {
        case .behind:
            return "behind"
        case .ahead, .capped:
            return "ahead"
        case .even:
            return "even"
        case .warmingUp, .ended:
            return "quiet"
        }
    }
}

enum Pace {
    static let evenThresholdPoints = 2.0
    static let warmupElapsedPercent = 1.0

    static func reading(usedPercent: Double, periodStart: Date, periodEnd: Date, now: Date) -> PaceReading {
        let duration = periodEnd.timeIntervalSince(periodStart)
        let hoursUntilReset = max(0, periodEnd.timeIntervalSince(now) / 3600)
        guard duration > 0 else {
            return PaceReading(
                status: .ended,
                usedPercent: usedPercent,
                elapsedPercent: 0,
                deltaPoints: 0,
                projectedEndPercent: nil,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: nil,
                pointsLabel: "Window ended",
                summary: "This usage window has no duration."
            )
        }

        let rawElapsed = now.timeIntervalSince(periodStart) / duration
        let elapsed = min(max(rawElapsed, 0), 1)
        let elapsedPercent = elapsed * 100
        let delta = usedPercent - elapsedPercent
        let elapsedHours = elapsed * duration / 3600
        let projected = elapsed > 0 ? usedPercent / elapsed : nil
        let hoursUntilCap = hoursUntilCap(
            usedPercent: usedPercent,
            projectedEndPercent: projected,
            elapsedHours: elapsedHours
        )

        if now >= periodEnd {
            return make(
                status: .ended,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: projected,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: hoursUntilCap,
                pointsLabel: "Window ended",
                summary: "This usage window has ended."
            )
        }

        if usedPercent >= 99.5 {
            return make(
                status: .capped,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: projected,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: 0,
                pointsLabel: "Pool used up",
                summary: "Weekly pool is used up. \(resetCountdown(hoursUntilReset))."
            )
        }

        if elapsedPercent < warmupElapsedPercent {
            return make(
                status: .warmingUp,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: nil,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: nil,
                pointsLabel: "Just reset",
                summary: "Just reset. Pace shows up after the first slice of the week."
            )
        }

        if let projected, projected >= 100, let hoursUntilCap {
            let beforeReset = Int(max(0, hoursUntilReset - hoursUntilCap).rounded())
            let beforeUnit = beforeReset == 1 ? "hour" : "hours"
            return make(
                status: .ahead,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: projected,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: hoursUntilCap,
                pointsLabel: pointsLabel(delta: delta, status: .ahead),
                summary: "At this rate the pool runs out in \(aboutHours(hoursUntilCap)), \(beforeReset) \(beforeUnit) before reset."
            )
        }

        if abs(delta) < evenThresholdPoints {
            return make(
                status: .even,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: projected,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: hoursUntilCap,
                pointsLabel: "Even with the week",
                summary: "At this rate the pool runs out as the week resets."
            )
        }

        if delta > 0 {
            return make(
                status: .ahead,
                usedPercent: usedPercent,
                elapsedPercent: elapsedPercent,
                delta: delta,
                projected: projected,
                hoursUntilReset: hoursUntilReset,
                hoursUntilCap: hoursUntilCap,
                pointsLabel: pointsLabel(delta: delta, status: .ahead),
                summary: finishSummary(projected: projected)
            )
        }

        return make(
            status: .behind,
            usedPercent: usedPercent,
            elapsedPercent: elapsedPercent,
            delta: delta,
            projected: projected,
            hoursUntilReset: hoursUntilReset,
            hoursUntilCap: hoursUntilCap,
            pointsLabel: pointsLabel(delta: delta, status: .behind),
            summary: finishSummary(projected: projected)
        )
    }

    static func resetCountdown(_ hours: Double) -> String {
        let rounded = Int(hours.rounded())
        if rounded < 1 { return "Resets in under an hour" }
        if rounded == 1 { return "Resets in 1 hour" }
        return "Resets in \(rounded) hours"
    }

    static func resetClock(_ date: Date, timeZone: TimeZone) -> String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = timeZone
        formatter.dateFormat = "EEE h:mm a"
        return formatter.string(from: date)
    }

    private static func hoursUntilCap(
        usedPercent: Double,
        projectedEndPercent: Double?,
        elapsedHours: Double
    ) -> Double? {
        guard let projectedEndPercent, projectedEndPercent > 100, usedPercent < 100, elapsedHours > 0 else {
            return nil
        }
        let burn = usedPercent / elapsedHours
        guard burn > 0 else { return nil }
        return (100 - usedPercent) / burn
    }

    private static func pointsLabel(delta: Double, status: PaceStatus) -> String {
        let points = Int(abs(delta).rounded())
        switch status {
        case .ahead:
            return "\(points) pts ahead"
        case .behind:
            return "\(points) pts behind"
        case .even:
            return "Even with the week"
        case .warmingUp:
            return "Just reset"
        case .capped:
            return "Pool used up"
        case .ended:
            return "Window ended"
        }
    }

    private static func finishSummary(projected: Double?) -> String {
        let percent = Int((projected ?? 0).rounded())
        return "At this rate the week ends near \(percent)%."
    }

    private static func aboutHours(_ hours: Double) -> String {
        let rounded = Int(hours.rounded())
        if rounded < 1 { return "under an hour" }
        if rounded == 1 { return "about 1 hour" }
        return "about \(rounded) hours"
    }

    private static func make(
        status: PaceStatus,
        usedPercent: Double,
        elapsedPercent: Double,
        delta: Double,
        projected: Double?,
        hoursUntilReset: Double,
        hoursUntilCap: Double?,
        pointsLabel: String,
        summary: String
    ) -> PaceReading {
        PaceReading(
            status: status,
            usedPercent: usedPercent,
            elapsedPercent: elapsedPercent,
            deltaPoints: delta,
            projectedEndPercent: projected,
            hoursUntilReset: hoursUntilReset,
            hoursUntilCap: hoursUntilCap,
            pointsLabel: pointsLabel,
            summary: summary
        )
    }
}
