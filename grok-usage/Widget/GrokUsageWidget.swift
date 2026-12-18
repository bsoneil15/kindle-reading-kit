import SwiftUI
import WidgetKit

struct UsageEntry: TimelineEntry {
    var date: Date
    var snapshot: UsageSnapshot
}

struct UsageProvider: TimelineProvider {
    func placeholder(in context: Context) -> UsageEntry {
        UsageEntry(date: UsageSnapshot.previewNow, snapshot: .preview)
    }

    func getSnapshot(in context: Context, completion: @escaping (UsageEntry) -> Void) {
        if context.isPreview {
            completion(UsageEntry(date: UsageSnapshot.previewNow, snapshot: .preview))
            return
        }
        let snapshot = SnapshotStore.load() ?? .signedOut
        completion(UsageEntry(date: Date(), snapshot: snapshot))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<UsageEntry>) -> Void) {
        let snapshot = SnapshotStore.load() ?? .signedOut
        let entry = UsageEntry(date: Date(), snapshot: snapshot)
        let next = Date().addingTimeInterval(15 * 60)
        completion(Timeline(entries: [entry], policy: .after(next)))
    }
}

struct GrokUsageWidgetEntryView: View {
    @Environment(\.widgetFamily) private var family
    var entry: UsageEntry

    var body: some View {
        UsageChrome(snapshot: entry.snapshot, now: entry.date, layout: layout)
            .containerBackground(.background, for: .widget)
    }

    private var layout: UsageLayout {
        switch family {
        case .systemSmall:
            return .small
        case .systemMedium:
            return .medium
        default:
            return .large
        }
    }
}

@main
struct GrokUsageWidgetBundle: WidgetBundle {
    var body: some Widget {
        GrokUsageWidget()
    }
}

struct GrokUsageWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "GrokUsage", provider: UsageProvider()) { entry in
            GrokUsageWidgetEntryView(entry: entry)
        }
        .configurationDisplayName("Grok usage")
        .description("Weekly pool, Grok Bot, Build, Chat, API, and the other product shares, plus reset and pace.")
        .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
    }
}
