import AppKit
import SwiftUI
import WidgetKit

@main
struct GrokUsageApp: App {
    @StateObject private var model = UsageModel()

    var body: some Scene {
        MenuBarExtra {
            MenuPanel(model: model)
        } label: {
            Text(model.menuTitle)
                .monospacedDigit()
        }
        .menuBarExtraStyle(.window)
    }
}

struct MenuPanel: View {
    @ObservedObject var model: UsageModel

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            UsageChrome(snapshot: model.snapshot, now: model.displayNow, layout: .panel)
            if !model.appGroupAvailable {
                Text("The widget cannot see this yet. Set the App Group \(SnapshotStore.appGroupID) on both targets and sign them with your team.")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
            Text(model.updatedLine)
                .font(.caption2)
                .foregroundStyle(.tertiary)
            HStack {
                Button(model.isRefreshing ? "Refreshing" : "Refresh") {
                    Task { await model.refresh(force: true) }
                }
                .disabled(model.isRefreshing)
                Spacer()
                Button("Quit") {
                    NSApplication.shared.terminate(nil)
                }
            }
        }
        .padding(14)
        .frame(width: 360)
        .onAppear {
            Task { await model.refresh(force: false) }
        }
    }
}

@MainActor
final class UsageModel: ObservableObject {
    @Published private(set) var snapshot: UsageSnapshot
    @Published private(set) var appGroupAvailable: Bool
    @Published private(set) var isRefreshing = false
    @Published private(set) var displayNow = Date()

    private var loop: Task<Void, Never>?
    private var lastRefresh = Date.distantPast

    init() {
        appGroupAvailable = SnapshotStore.appGroupURL() != nil
        snapshot = SnapshotStore.load() ?? .signedOut
        loop = Task { [weak self] in
            await self?.run()
        }
    }

    var menuTitle: String {
        if let used = snapshot.usedPercent {
            return UsageFormat.percent(used)
        }
        return "Grok"
    }

    var updatedLine: String {
        guard snapshot.fetchedAt.timeIntervalSince1970 > 0 else {
            return "Not loaded yet"
        }
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return "Updated \(formatter.string(from: snapshot.fetchedAt))"
    }

    func refresh(force: Bool) async {
        let now = Date()
        if isRefreshing { return }
        if !force, now.timeIntervalSince(lastRefresh) < 30 { return }
        isRefreshing = true
        lastRefresh = now
        defer { isRefreshing = false }
        displayNow = now

        let bot = await GrokBotClient.load()
        do {
            let credential = try GrokAuthFile.load(now: now)
            var fresh = try await BillingClient.fetch(credential: credential, now: now)
            fresh.grokBot = bot.meter
            fresh.grokBotNote = bot.note
            let stored = apply(fresh, now: now)
            snapshot = stored
            WidgetCenter.shared.reloadAllTimelines()
        } catch {
            var kept = snapshot.hasReading ? snapshot : .signedOut
            kept.error = error.localizedDescription
            kept.fetchedAt = now
            kept.grokBot = bot.meter ?? kept.grokBot
            kept.grokBotNote = bot.note
            snapshot = kept
            if snapshot.hasReading || snapshot.grokBot != nil {
                try? SnapshotStore.save(snapshot)
                WidgetCenter.shared.reloadAllTimelines()
            }
        }
    }

    private func apply(_ fresh: UsageSnapshot, now: Date) -> UsageSnapshot {
        let previous = SnapshotStore.load()
        if !fresh.hasReading, let previous, previous.hasReading {
            var kept = previous
            kept.error = fresh.error ?? "Grok billing had no usage period."
            kept.fetchedAt = now
            kept.grokBot = fresh.grokBot ?? previous.grokBot
            kept.grokBotNote = fresh.grokBotNote
            try? SnapshotStore.save(kept)
            return kept
        }
        let merged = fresh.incorporating(previous)
        try? SnapshotStore.save(merged)
        return merged
    }

    private func run() async {
        await refresh(force: true)
        while !Task.isCancelled {
            try? await Task.sleep(nanoseconds: 5 * 60 * 1_000_000_000)
            await refresh(force: false)
        }
    }
}
