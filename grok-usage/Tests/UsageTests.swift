import XCTest

final class UsageTests: XCTestCase {
    private let weekStart = GrokDate.parse("2026-12-12T15:46:00Z")!
    private let weekEnd = GrokDate.parse("2026-12-19T15:46:00Z")!
    private let now = GrokDate.parse("2026-12-18T16:50:00Z")!

    func testBehindPaceOnTheSampleWeek() {
        let reading = Pace.reading(usedPercent: 62, periodStart: weekStart, periodEnd: weekEnd, now: now)
        XCTAssertEqual(reading.status, .behind)
        XCTAssertEqual(reading.elapsedPercent, 86.35, accuracy: 0.05)
        XCTAssertEqual(reading.pointsLabel, "24 pts behind")
        XCTAssertEqual(reading.summary, "At this rate the week ends near 72%.")
        XCTAssertEqual(reading.hoursUntilReset, 22.93, accuracy: 0.05)
    }

    func testEvenPace() {
        let reading = Pace.reading(usedPercent: 86, periodStart: weekStart, periodEnd: weekEnd, now: now)
        XCTAssertEqual(reading.status, .even)
        XCTAssertEqual(reading.pointsLabel, "Even with the week")
    }

    func testAheadPaceRunsOutBeforeReset() {
        let reading = Pace.reading(usedPercent: 96, periodStart: weekStart, periodEnd: weekEnd, now: now)
        XCTAssertEqual(reading.status, .ahead)
        XCTAssertEqual(reading.pointsLabel, "10 pts ahead")
        XCTAssertEqual(reading.summary, "At this rate the pool runs out in about 6 hours, 17 hours before reset.")
        XCTAssertEqual(reading.hoursUntilCap ?? 0, 6.04, accuracy: 0.1)
    }

    func testWarmupAndCap() {
        let justReset = Pace.reading(usedPercent: 0, periodStart: weekStart, periodEnd: weekEnd, now: weekStart.addingTimeInterval(60))
        XCTAssertEqual(justReset.status, .warmingUp)
        let capped = Pace.reading(usedPercent: 100, periodStart: weekStart, periodEnd: weekEnd, now: now)
        XCTAssertEqual(capped.status, .capped)
    }

    func testResetClockUsesEasternTime() {
        let zone = TimeZone(identifier: "America/New_York")!
        let label = Pace.resetClock(weekEnd, timeZone: zone)
        XCTAssertTrue(label.contains("Sat"))
        XCTAssertTrue(label.contains("10:46"))
    }

    func testProductSharesIncludeZerosAndKnownNames() throws {
        let json = """
        {
          "config": {
            "creditUsagePercent": 62,
            "currentPeriod": {
              "type": "USAGE_PERIOD_TYPE_WEEKLY",
              "start": "2026-12-12T15:46:00Z",
              "end": "2026-12-19T15:46:00Z"
            },
            "productUsage": [
              {"product": "GrokBuild", "usagePercent": 41},
              {"product": "PRODUCT_GROK_BUILD", "usagePercent": 1},
              {"product": "GrokChat", "usagePercent": 15},
              {"product": "Api", "usagePercent": 6},
              {"product": "GrokImagine"},
              {"product": "GrokTasks", "usagePercent": 0},
              {"product": "GrokAppBuilder"},
              {"product": "GrokVoice", "usagePercent": 0}
            ]
          }
        }
        """.data(using: .utf8)!
        let snapshot = try BillingDecode.snapshot(credits: json, monthly: nil, now: now)
        XCTAssertEqual(snapshot.products.map(\.name), ["Build", "Chat", "API", "Imagine", "Tasks", "App Builder", "Voice"])
        XCTAssertEqual(snapshot.products.map(\.percent), [42, 15, 6, 0, 0, 0, 0])
        let encoded = try JSONEncoder().encode(snapshot)
        XCTAssertFalse(String(data: encoded, encoding: .utf8)!.contains("secret-token"))
    }

    func testKnownProductsStayWhenTheReplyOmitsThem() throws {
        let json = """
        {
          "config": {
            "creditUsagePercent": 41,
            "currentPeriod": {
              "type": "USAGE_PERIOD_TYPE_WEEKLY",
              "start": "2026-12-12T15:46:00Z",
              "end": "2026-12-19T15:46:00Z"
            },
            "productUsage": [{"product": "GrokBuild", "usagePercent": 41}]
          }
        }
        """.data(using: .utf8)!
        let snapshot = try BillingDecode.snapshot(credits: json, monthly: nil, now: now)
        XCTAssertEqual(snapshot.products.map(\.name), BillingDecode.alwaysShown)
        XCTAssertEqual(snapshot.products.map(\.percent), [41, 0, 0, 0, 0, 0])
    }

    func testMissingWeeklyPercentIsZeroInsideAPeriod() throws {
        let json = """
        {"config":{"currentPeriod":{"type":"USAGE_PERIOD_TYPE_WEEKLY","start":"2026-12-12T15:46:00Z","end":"2026-12-19T15:46:00Z"}}}
        """.data(using: .utf8)!
        let snapshot = try BillingDecode.snapshot(credits: json, monthly: nil, now: now)
        XCTAssertEqual(snapshot.usedPercent, 0)
        XCTAssertNil(snapshot.error)
    }

    func testMonthlyUsedStaysUnknownWhenAbsent() throws {
        let credits = """
        {"config":{"creditUsagePercent":10,"currentPeriod":{"type":"USAGE_PERIOD_TYPE_WEEKLY","start":"2026-12-12T15:46:00Z","end":"2026-12-19T15:46:00Z"}}}
        """.data(using: .utf8)!
        let monthly = """
        {"config":{"monthlyLimit":{"val":"15000"}}}
        """.data(using: .utf8)!
        let snapshot = try BillingDecode.snapshot(credits: credits, monthly: monthly, now: now)
        XCTAssertNil(snapshot.monthlyUsedCents)
        XCTAssertEqual(snapshot.monthlyLimitCents, 15000)
    }

    func testFractionalBillingDate() {
        let date = GrokDate.parse("2026-07-07T10:46:52.885620+00:00")
        let whole = GrokDate.parse("2026-07-07T10:46:52Z")
        XCTAssertNotNil(date)
        XCTAssertNotNil(whole)
        XCTAssertEqual(date!.timeIntervalSince(whole!), 0.886, accuracy: 0.002)
    }

    func testGrokBotMeter() throws {
        let json = """
        {
          "currentPeriodStart": "2026-12-14T15:46:00Z",
          "nextResetTimestampUtc": "2026-12-21T15:46:00Z",
          "usagePercent": 28,
          "hasNonZeroIncludedLimit": true,
          "grokPlanLabel": "Grok Bot Plan",
          "onDemandSettings": {"enabled": false}
        }
        """.data(using: .utf8)!
        let meter = try XCTUnwrap(GrokBotDecode.meter(from: json))
        XCTAssertEqual(meter.usedPercent, 28)
        XCTAssertEqual(meter.planLabel, "Grok Bot Plan")
        XCTAssertEqual(meter.periodEnd, GrokDate.parse("2026-12-21T15:46:00Z"))
    }

    func testGrokBotSecretsAcceptAStringWrappedAccount() throws {
        let json = """
        {"cursor-accounts":"{\\"active\\":\\"acct\\",\\"accounts\\":{\\"acct\\":{\\"cursor-access-token\\":\\"stored-token\\"}}}"}
        """.data(using: .utf8)!
        XCTAssertEqual(try GrokBotSecrets.accessTokenField(from: json), "stored-token")
    }

    func testAuthFilePrefersTheSessionOverAnAPIKey() throws {
        let json = """
        {
          "xai::api_key": {"key":"api-key","auth_mode":"api_key","user_id":"","create_time":"2026-12-01T00:00:00Z"},
          "https://auth.x.ai::b1a00492-073a-47ea-816f-4c329264a828": {
            "key":"session-token","auth_mode":"oidc","user_id":"user-1","expires_at":"2026-12-31T00:00:00Z"
          }
        }
        """.data(using: .utf8)!
        let credential = try GrokAuthFile.credential(from: json, now: now)
        XCTAssertEqual(credential.token, "session-token")
        XCTAssertEqual(credential.userId, "user-1")
    }

    func testSnapshotRoundTripDropsSamplesFromThePreviousWeek() throws {
        let previous = UsageSnapshot(
            fetchedAt: weekStart.addingTimeInterval(-86_400),
            usedPercent: 90,
            periodStart: weekStart.addingTimeInterval(-604_800),
            periodEnd: weekStart,
            periodLabel: "Weekly",
            products: [],
            samples: [UsageSample(at: weekStart.addingTimeInterval(-3_600), usedPercent: 90)],
            error: nil
        )
        let fresh = UsageSnapshot(
            fetchedAt: now,
            usedPercent: 62,
            periodStart: weekStart,
            periodEnd: weekEnd,
            periodLabel: "Weekly",
            products: [ProductShare(name: "Build", percent: 62)],
            samples: [],
            grokBot: GrokBotMeter(usedPercent: 28, periodStart: nil, periodEnd: nil, planLabel: "Grok Bot", onDemandEnabled: false),
            error: nil
        )
        let merged = fresh.incorporating(previous)
        XCTAssertEqual(merged.samples.count, 1)
        XCTAssertEqual(merged.samples[0].usedPercent, 62)
        XCTAssertEqual(merged.grokBot?.usedPercent, 28)
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("grok-usage-\(UUID().uuidString).json")
        try SnapshotStore.save(merged, to: url)
        defer { try? FileManager.default.removeItem(at: url) }
        XCTAssertEqual(SnapshotStore.load(from: url)?.products.first?.name, "Build")
    }
}
