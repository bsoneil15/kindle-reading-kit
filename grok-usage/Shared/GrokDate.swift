import Foundation

enum GrokDate {
    static func parse(_ value: String) -> Date? {
        let fractional = ISO8601DateFormatter()
        fractional.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        if let date = fractional.date(from: value) {
            return date
        }
        if let shortened = trimmingFraction(value, maxDigits: 3), shortened != value,
           let date = fractional.date(from: shortened) {
            return date
        }
        let plain = ISO8601DateFormatter()
        plain.formatOptions = [.withInternetDateTime]
        if let date = plain.date(from: value) {
            return date
        }
        if let shortened = trimmingFraction(value, maxDigits: 0) {
            return plain.date(from: shortened)
        }
        return nil
    }

    private static func trimmingFraction(_ value: String, maxDigits: Int) -> String? {
        guard let dot = value.firstIndex(of: ".") else { return nil }
        var end = value.index(after: dot)
        var digits = 0
        while end < value.endIndex, value[end].isNumber {
            if digits < maxDigits {
                digits += 1
                end = value.index(after: end)
            } else {
                break
            }
        }
        var rest = end
        while rest < value.endIndex, value[rest].isNumber {
            rest = value.index(after: rest)
        }
        guard rest != end else { return nil }
        var copy = value
        copy.removeSubrange(end..<rest)
        return copy
    }
}
