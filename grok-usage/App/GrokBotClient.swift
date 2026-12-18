import CommonCrypto
import Foundation
import Security

struct GrokBotLoad {
    var meter: GrokBotMeter?
    var note: String?
}

enum GrokBotClient {
    private static let usageURL = URL(string: "https://api2.cursor.sh/aiserver.v1.DashboardService/GetSandUsageStatus")!

    static func load(session: URLSession = .shared) async -> GrokBotLoad {
        let secretsURL = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Application Support/Grok Bot/sand-secrets.json")
        guard FileManager.default.fileExists(atPath: secretsURL.path) else {
            return GrokBotLoad(meter: nil, note: nil)
        }
        do {
            let data = try Data(contentsOf: secretsURL)
            let stored = try GrokBotSecrets.accessTokenField(from: data)
            let token = try bearer(from: stored)
            var request = URLRequest(url: usageURL)
            request.httpMethod = "POST"
            request.timeoutInterval = 15
            request.httpBody = Data("{}".utf8)
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.setValue("1", forHTTPHeaderField: "Connect-Protocol-Version")
            request.setValue("sand", forHTTPHeaderField: "x-cursor-client-type")
            request.setValue("0.1.0", forHTTPHeaderField: "x-cursor-client-version")
            request.setValue("true", forHTTPHeaderField: "x-ghost-mode")
            let (body, response) = try await session.data(for: request)
            let status = (response as? HTTPURLResponse)?.statusCode ?? 0
            guard (200..<300).contains(status) else {
                if status == 401 {
                    return GrokBotLoad(meter: nil, note: "Grok Bot login expired. Open Grok Bot and sign in again.")
                }
                return GrokBotLoad(meter: nil, note: "Grok Bot usage returned HTTP \(status).")
            }
            if let meter = GrokBotDecode.meter(from: body) {
                return GrokBotLoad(meter: meter, note: nil)
            }
            return GrokBotLoad(meter: nil, note: "Grok Bot did not report a weekly allowance.")
        } catch GrokBotError.signedOut {
            return GrokBotLoad(meter: nil, note: "Open Grok Bot and sign in, then refresh.")
        } catch GrokBotError.locked {
            return GrokBotLoad(meter: nil, note: "Grok Bot is installed, but its login is locked in Keychain.")
        } catch {
            return GrokBotLoad(meter: nil, note: "Grok Bot is installed, but its login could not be read.")
        }
    }

    private static func bearer(from stored: String) throws -> String {
        guard let raw = Data(base64Encoded: stored), raw.starts(with: Data("v10".utf8)) else {
            if stored.split(separator: ".").count == 3 { return stored }
            throw GrokBotError.unreadable
        }
        let password = try keychainPassword()
        return try decryptV10(raw.dropFirst(3), password: password)
    }

    private static func keychainPassword() throws -> String {
        let pairs = [
            ("Grok Bot Safe Storage", "Grok Bot Key"),
            ("Grok Bot", "Grok Bot Key"),
        ]
        for (service, account) in pairs {
            var item: CFTypeRef?
            let query: [String: Any] = [
                kSecClass as String: kSecClassGenericPassword,
                kSecAttrService as String: service,
                kSecAttrAccount as String: account,
                kSecReturnData as String: true,
                kSecMatchLimit as String: kSecMatchLimitOne,
            ]
            let status = SecItemCopyMatching(query as CFDictionary, &item)
            guard status == errSecSuccess, let data = item as? Data else { continue }
            let password = String(data: data, encoding: .utf8)?
                .trimmingCharacters(in: .controlCharacters) ?? ""
            if !password.isEmpty { return password }
        }
        throw GrokBotError.locked
    }

    private static func decryptV10(_ payload: Data, password: String) throws -> String {
        let salt = Data("saltysalt".utf8)
        var key = Data(count: 16)
        let passwordData = Data(password.utf8)
        let derived = key.withUnsafeMutableBytes { keyBytes -> Int32 in
            passwordData.withUnsafeBytes { passBytes in
                salt.withUnsafeBytes { saltBytes in
                    CCKeyDerivationPBKDF(
                        CCPBKDFAlgorithm(kCCPBKDF2),
                        passBytes.bindMemory(to: Int8.self).baseAddress,
                        passwordData.count,
                        saltBytes.bindMemory(to: UInt8.self).baseAddress,
                        salt.count,
                        CCPseudoRandomAlgorithm(kCCPRFHmacAlgSHA1),
                        1003,
                        keyBytes.bindMemory(to: UInt8.self).baseAddress,
                        16
                    )
                }
            }
        }
        guard derived == kCCSuccess else { throw GrokBotError.unreadable }
        let iv = Data(repeating: 0x20, count: kCCBlockSizeAES128)
        var output = Data(count: payload.count + kCCBlockSizeAES128)
        var moved = 0
        let status = output.withUnsafeMutableBytes { outBytes in
            payload.withUnsafeBytes { inBytes in
                key.withUnsafeBytes { keyBytes in
                    iv.withUnsafeBytes { ivBytes in
                        CCCrypt(
                            CCOperation(kCCDecrypt),
                            CCAlgorithm(kCCAlgorithmAES),
                            CCOptions(kCCOptionPKCS7Padding),
                            keyBytes.baseAddress,
                            key.count,
                            ivBytes.baseAddress,
                            inBytes.baseAddress,
                            payload.count,
                            outBytes.baseAddress,
                            outBytes.count,
                            &moved
                        )
                    }
                }
            }
        }
        guard status == kCCSuccess else { throw GrokBotError.unreadable }
        output.removeSubrange(moved..<output.count)
        guard let text = String(data: output, encoding: .utf8), !text.isEmpty else {
            throw GrokBotError.unreadable
        }
        return text
    }
}
