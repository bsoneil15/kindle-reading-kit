import SwiftUI

enum UsageLayout {
    case small
    case medium
    case large
    case panel
}

struct UsageChrome: View {
    var snapshot: UsageSnapshot
    var now: Date
    var layout: UsageLayout

    private var reading: PaceReading? {
        guard let used = snapshot.usedPercent, let start = snapshot.periodStart, let end = snapshot.periodEnd else {
            return nil
        }
        return Pace.reading(usedPercent: used, periodStart: start, periodEnd: end, now: now)
    }

    var body: some View {
        if let reading {
            readingBody(reading)
        } else {
            VStack(alignment: .leading, spacing: 8) {
                Text(snapshot.error ?? "Open Grok Usage in the menu bar to load this week.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                botBlock
                productList(compact: false)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        }
    }

    @ViewBuilder
    private func readingBody(_ reading: PaceReading) -> some View {
        switch layout {
        case .small:
            small(reading)
        case .medium:
            medium(reading, compact: true)
        case .large:
            large(reading)
        case .panel:
            VStack(alignment: .leading, spacing: 10) {
                medium(reading, compact: false)
                if let error = snapshot.error {
                    Text(error)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
        }
    }

    private func small(_ reading: PaceReading) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            header
            Text(UsageFormat.percent(reading.usedPercent))
                .font(.system(size: 28, weight: .semibold))
                .padding(.top, 8)
            Text(reading.pointsLabel)
                .font(.caption.weight(.semibold))
                .foregroundStyle(paceColor(reading))
            Spacer(minLength: 8)
            PaceBar(usedPercent: reading.usedPercent, elapsedPercent: reading.elapsedPercent)
            Text(Pace.resetCountdown(reading.hoursUntilReset))
                .font(.caption2)
                .foregroundStyle(.secondary)
                .padding(.top, 8)
            if let end = snapshot.periodEnd {
                Text(Pace.resetClock(end, timeZone: .current))
                    .font(.caption2)
                    .foregroundStyle(.primary)
            }
            if let bot = snapshot.grokBot {
                Text("Grok Bot \(UsageFormat.percent(bot.usedPercent))")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                    .padding(.top, 4)
            }
        }
    }

    private func medium(_ reading: PaceReading, compact: Bool) -> some View {
        HStack(alignment: .top, spacing: 14) {
            VStack(alignment: .leading, spacing: 0) {
                Text("\(snapshot.periodLabel) pool")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Text(UsageFormat.percent(reading.usedPercent))
                    .font(.system(size: 28, weight: .semibold))
                    .padding(.top, 4)
                Text(reading.pointsLabel)
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(paceColor(reading))
                PaceBar(usedPercent: reading.usedPercent, elapsedPercent: reading.elapsedPercent)
                    .padding(.top, 10)
                Text(resetLine)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                    .padding(.top, 6)
            }
            .frame(width: 132, alignment: .leading)

            VStack(alignment: .leading, spacing: 8) {
                monthlyLine
                botBlock
                productList(compact: compact)
                onDemandLine
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }

    private func large(_ reading: PaceReading) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("Grok")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Spacer()
                Text(Pace.resetCountdown(reading.hoursUntilReset))
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
            HStack(alignment: .firstTextBaseline) {
                Text(UsageFormat.percent(reading.usedPercent))
                    .font(.system(size: 28, weight: .semibold))
                Spacer()
                Text(reading.pointsLabel)
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(paceColor(reading))
            }
            Text(reading.summary)
                .font(.caption)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
            PaceBar(usedPercent: reading.usedPercent, elapsedPercent: reading.elapsedPercent)
            Text("Bar is the shared \(snapshot.periodLabel.lowercased()) pool. Tick is an even burn at \(UsageFormat.percent(reading.elapsedPercent)).")
                .font(.caption2)
                .foregroundStyle(.tertiary)
            botBlock
            productList(compact: false)
            monthlyLine
            onDemandLine
            Spacer(minLength: 4)
            HStack {
                Text("Used this week")
                Spacer()
                Text("Dashed line is an even burn")
            }
            .font(.caption2)
            .foregroundStyle(.tertiary)
            PaceSparkline(
                samples: lineSamples(reading: reading),
                start: snapshot.periodStart ?? now,
                end: snapshot.periodEnd ?? now
            )
        }
    }

    private var header: some View {
        HStack {
            Text("Grok")
                .font(.caption)
                .foregroundStyle(.secondary)
            Spacer()
            Text(snapshot.periodLabel)
                .font(.caption2)
                .foregroundStyle(.tertiary)
        }
    }

    private var resetLine: String {
        guard let end = snapshot.periodEnd else {
            return Pace.resetCountdown(reading?.hoursUntilReset ?? 0)
        }
        return "\(Pace.resetCountdown(reading?.hoursUntilReset ?? 0)) · \(Pace.resetClock(end, timeZone: .current))"
    }

    @ViewBuilder
    private var botBlock: some View {
        if let bot = snapshot.grokBot {
            VStack(alignment: .leading, spacing: 3) {
                HStack {
                    Text(bot.planLabel)
                    Spacer(minLength: 8)
                    Text(UsageFormat.percent(bot.usedPercent))
                }
                .font(.caption2)
                .foregroundStyle(.secondary)
                ShareMeter(percent: bot.usedPercent, tint: .accentColor)
                if let start = bot.periodStart, let end = bot.periodEnd {
                    let pace = Pace.reading(usedPercent: bot.usedPercent, periodStart: start, periodEnd: end, now: now)
                    Text("\(pace.pointsLabel) · own weekly pool · \(Pace.resetCountdown(pace.hoursUntilReset))")
                        .font(.caption2)
                        .foregroundStyle(.tertiary)
                } else {
                    Text("Own weekly pool")
                        .font(.caption2)
                        .foregroundStyle(.tertiary)
                }
            }
        } else if let note = snapshot.grokBotNote {
            Text(note)
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
    }

    private func productList(compact: Bool) -> some View {
        let named: Set<String> = ["Build", "Chat", "API"]
        let rows = snapshot.products.filter { product in
            !compact || product.percent > 0 || named.contains(product.name)
        }
        return VStack(alignment: .leading, spacing: 6) {
            if !rows.isEmpty {
                Text("Pool shares")
                    .font(.caption2)
                    .foregroundStyle(.tertiary)
            }
            ForEach(rows) { product in
                ShareRow(name: product.name, percent: product.percent)
            }
        }
    }

    @ViewBuilder
    private var onDemandLine: some View {
        if let used = snapshot.onDemandUsedCents, let cap = snapshot.onDemandCapCents {
            labeledValue("On demand", "\(UsageFormat.dollars(cents: used)) of \(UsageFormat.dollars(cents: cap))")
        }
    }

    @ViewBuilder
    private var monthlyLine: some View {
        if let used = snapshot.monthlyUsedCents, let limit = snapshot.monthlyLimitCents, limit > 0 {
            VStack(alignment: .leading, spacing: 3) {
                labeledValue(
                    "Monthly included",
                    "\(UsageFormat.dollars(cents: used)) of \(UsageFormat.dollars(cents: limit))"
                )
                ShareMeter(percent: min(Double(used) / Double(limit) * 100, 100), tint: .secondary)
            }
        }
    }

    private func labeledValue(_ label: String, _ value: String) -> some View {
        HStack {
            Text(label)
            Spacer(minLength: 8)
            Text(value)
        }
        .font(.caption2)
        .foregroundStyle(.secondary)
    }

    private func lineSamples(reading: PaceReading) -> [UsageSample] {
        guard let used = snapshot.usedPercent else { return snapshot.samples }
        var samples = snapshot.samples
        let tip = min(now, snapshot.periodEnd ?? now)
        if let last = samples.last, abs(last.usedPercent - used) < 0.05, abs(last.at.timeIntervalSince(tip)) < 60 {
            return samples
        }
        samples.append(UsageSample(at: tip, usedPercent: used))
        return samples
    }

    private func paceColor(_ reading: PaceReading) -> Color {
        switch reading.status {
        case .behind:
            return .green
        case .ahead, .capped:
            return .orange
        case .even:
            return .blue
        case .warmingUp, .ended:
            return .secondary
        }
    }
}

struct PaceBar: View {
    var usedPercent: Double
    var elapsedPercent: Double

    var body: some View {
        GeometryReader { geo in
            let width = geo.size.width
            ZStack(alignment: .leading) {
                Capsule()
                    .fill(Color.primary.opacity(0.12))
                    .frame(height: 6)
                    .offset(y: 4)
                Capsule()
                    .fill(Color.accentColor)
                    .frame(width: width * fraction(usedPercent), height: 6)
                    .offset(y: 4)
                Rectangle()
                    .fill(Color.primary)
                    .frame(width: 2, height: 14)
                    .offset(x: width * fraction(elapsedPercent) - 1)
            }
        }
        .frame(height: 14)
        .accessibilityLabel("Used \(UsageFormat.percent(usedPercent)), even burn \(UsageFormat.percent(elapsedPercent))")
    }

    private func fraction(_ percent: Double) -> CGFloat {
        CGFloat(min(max(percent, 0), 100) / 100)
    }
}

struct ShareRow: View {
    var name: String
    var percent: Double

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack {
                Text(name)
                Spacer(minLength: 8)
                Text(UsageFormat.percent(percent))
            }
            .font(.caption2)
            .foregroundStyle(.secondary)
            ShareMeter(percent: percent, tint: .accentColor)
        }
    }
}

struct ShareMeter: View {
    var percent: Double
    var tint: Color

    var body: some View {
        GeometryReader { geo in
            ZStack(alignment: .leading) {
                Capsule().fill(Color.primary.opacity(0.12))
                Capsule()
                    .fill(tint)
                    .frame(width: geo.size.width * CGFloat(min(max(percent, 0), 100) / 100))
            }
        }
        .frame(height: 4)
    }
}

struct PaceSparkline: View {
    var samples: [UsageSample]
    var start: Date
    var end: Date

    var body: some View {
        GeometryReader { geo in
            let width = geo.size.width
            let height = geo.size.height
            let span = max(end.timeIntervalSince(start), 1)
            Path { path in
                path.move(to: CGPoint(x: 0, y: height))
                path.addLine(to: CGPoint(x: width, y: 0))
            }
            .stroke(Color.secondary.opacity(0.7), style: StrokeStyle(lineWidth: 1, dash: [3, 3]))
            Path { path in
                let ordered = samples.sorted { $0.at < $1.at }
                guard let first = ordered.first else { return }
                path.move(to: CGPoint(x: xPosition(first.at, span: span, width: width), y: yPosition(first.usedPercent, height: height)))
                for sample in ordered.dropFirst() {
                    path.addLine(to: CGPoint(x: xPosition(sample.at, span: span, width: width), y: yPosition(sample.usedPercent, height: height)))
                }
            }
            .stroke(Color.accentColor, style: StrokeStyle(lineWidth: 1.5, lineJoin: .round))
        }
        .frame(height: 64)
        .accessibilityLabel("Weekly usage against an even burn")
    }

    private func xPosition(_ date: Date, span: TimeInterval, width: CGFloat) -> CGFloat {
        let fraction = min(max(date.timeIntervalSince(start) / span, 0), 1)
        return CGFloat(fraction) * width
    }

    private func yPosition(_ percent: Double, height: CGFloat) -> CGFloat {
        height - CGFloat(min(max(percent, 0), 100) / 100) * height
    }
}
