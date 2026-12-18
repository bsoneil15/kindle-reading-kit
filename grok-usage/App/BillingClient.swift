import Foundation

enum BillingClient {
    static let creditsURL = URL(string: "https://cli-chat-proxy.grok.com/v1/billing?format=credits")!
    static let monthlyURL = URL(string: "https://cli-chat-proxy.grok.com/v1/billing")!

    static func fetch(credential: GrokCredential, now: Date = Date(), session: URLSession = .shared) async throws -> UsageSnapshot {
        async let credits = data(url: creditsURL, credential: credential, session: session)
        async let monthly = data(url: monthlyURL, credential: credential, session: session)
        let creditsData = try await credits
        let monthlyData = try await monthly
        return try BillingDecode.snapshot(credits: creditsData, monthly: monthlyData, now: now)
    }

    private static func data(url: URL, credential: GrokCredential, session: URLSession) async throws -> Data {
        var request = URLRequest(url: url)
        request.timeoutInterval = 15
        request.setValue("Bearer \(credential.token)", forHTTPHeaderField: "Authorization")
        request.setValue("xai-grok-cli", forHTTPHeaderField: "X-XAI-Token-Auth")
        request.setValue(clientVersion(), forHTTPHeaderField: "x-grok-client-version")
        if !credential.userId.isEmpty {
            request.setValue(credential.userId, forHTTPHeaderField: "x-userid")
        }
        let (data, response) = try await session.data(for: request)
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        guard (200..<300).contains(status) else {
            if status == 401 {
                throw BillingClientError.unauthorized
            }
            throw BillingClientError.http(status)
        }
        return data
    }

    private static func clientVersion() -> String {
        let home = ProcessInfo.processInfo.environment["GROK_HOME"].flatMap { $0.isEmpty ? nil : $0 }
            ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".grok").path
        let url = URL(fileURLWithPath: home, isDirectory: true).appendingPathComponent("version.json")
        guard let data = try? Data(contentsOf: url),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            return "0.1.0"
        }
        if let version = object["version"] as? String, !version.isEmpty {
            return version
        }
        if let version = object["tag"] as? String, !version.isEmpty {
            return version
        }
        return "0.1.0"
    }
}

enum BillingClientError: Error, LocalizedError {
    case unauthorized
    case http(Int)

    var errorDescription: String? {
        switch self {
        case .unauthorized:
            return "Grok login expired. Run grok login in Terminal."
        case .http(let status):
            return "Grok billing returned HTTP \(status)."
        }
    }
}
