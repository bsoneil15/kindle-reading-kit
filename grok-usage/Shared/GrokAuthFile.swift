import Foundation

struct GrokCredential: Equatable {
    var token: String
    var userId: String
    var scope: String
}

enum GrokAuthFile {
    static let preferredScope = "https://auth.x.ai::b1a00492-073a-47ea-816f-4c329264a828"
    static let legacyScope = "https://accounts.x.ai/sign-in"
    static let apiKeyScope = "xai::api_key"

    static func defaultURL() -> URL {
        let env = ProcessInfo.processInfo.environment
        if let override = env["GROK_AUTH_PATH"], !override.isEmpty {
            return URL(fileURLWithPath: override)
        }
        if let home = env["GROK_HOME"], !home.isEmpty {
            return URL(fileURLWithPath: home, isDirectory: true).appendingPathComponent("auth.json")
        }
        let home = FileManager.default.homeDirectoryForCurrentUser
        return home.appendingPathComponent(".grok/auth.json")
    }

    static func load(from url: URL = defaultURL(), now: Date = Date()) throws -> GrokCredential {
        let data: Data
        do {
            data = try Data(contentsOf: url)
        } catch {
            throw GrokAuthError.missing(url.path)
        }
        do {
            return try credential(from: data, now: now)
        } catch let error as GrokAuthError {
            throw error
        } catch {
            throw GrokAuthError.unreadable(url.path)
        }
    }

    static func credential(from data: Data, now: Date = Date()) throws -> GrokCredential {
        let root = try JSONSerialization.jsonObject(with: data)
        guard let map = root as? [String: Any] else {
            throw GrokAuthError.unreadable("auth.json")
        }
        let candidates = map.compactMap { scope, value -> AuthCandidate? in
            guard let object = value as? [String: Any] else { return nil }
            guard let token = object["key"] as? String, !token.isEmpty else { return nil }
            let userId = object["user_id"] as? String ?? ""
            let mode = (object["auth_mode"] as? String ?? "").lowercased()
            let expires = (object["expires_at"] as? String).flatMap(GrokDate.parse)
            return AuthCandidate(scope: scope, token: token, userId: userId, mode: mode, expires: expires)
        }
        let live = candidates.filter { candidate in
            guard let expires = candidate.expires else { return true }
            return expires > now
        }
        guard let chosen = pick(live) else {
            if candidates.isEmpty {
                throw GrokAuthError.unreadable("auth.json")
            }
            throw GrokAuthError.expired
        }
        return GrokCredential(token: chosen.token, userId: chosen.userId, scope: chosen.scope)
    }

    private struct AuthCandidate {
        var scope: String
        var token: String
        var userId: String
        var mode: String
        var expires: Date?
    }

    private static func pick(_ candidates: [AuthCandidate]) -> AuthCandidate? {
        if let preferred = candidates.first(where: { $0.scope == preferredScope }) {
            return preferred
        }
        if let legacy = candidates.first(where: { $0.scope == legacyScope }) {
            return legacy
        }
        if let session = candidates.first(where: { $0.scope != apiKeyScope && $0.mode != "api_key" }) {
            return session
        }
        return candidates.first
    }
}

enum GrokAuthError: Error, Equatable, LocalizedError {
    case missing(String)
    case unreadable(String)
    case expired

    var errorDescription: String? {
        switch self {
        case .missing(let path):
            return "No Grok login at \(path). Run grok login in Terminal."
        case .unreadable:
            return "Could not read the Grok login file. Run grok login in Terminal."
        case .expired:
            return "Grok login expired. Run grok login in Terminal."
        }
    }
}
