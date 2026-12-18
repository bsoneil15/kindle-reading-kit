# Grok Usage

A Mac menu-bar app and desktop widget for the weekly Grok pool.

The menu bar shows the shared weekly percent, whether that pace is ahead of or behind an even burn, and the reset. Next to it:

- **Grok Bot** is its own weekly allowance, read from the Grok Bot app on this Mac when that app is signed in.
- **Build, Chat, API, Imagine, Tasks, and App Builder** are shares of that one weekly pool. Each of those rows stays visible. A missing percent is 0%. Any other product in the billing reply is added after them.
- The menu and the large widget list every share, including the zeros. The medium widget keeps Build, Chat, and API, and adds the others once they have been used.
- The monthly included allowance, in dollars, sits under those shares.

## Open it

Xcode 16 or later, on a Mac:

1. Open `GrokUsage.xcodeproj`.
2. Select the GrokUsage and GrokUsageWidget targets and set your development team on both.
3. If signing asks for the App Group, add `group.com.grokusage.shared` to both targets. It is already in the entitlement files.
4. Run GrokUsage. The menu-bar item is the weekly percent.
5. Add the Grok Usage widget from the desktop widget gallery. Small is the glance, medium adds the product shares, large adds the pace sentence and the week curve.

`grok login` has to have been run on this Mac. The app reads `~/.grok/auth.json` (or `GROK_HOME` / `GROK_AUTH_PATH`) and does not copy the token into the widget. The widget only reads the usage snapshot.

Grok Bot appears when `~/Library/Application Support/Grok Bot/sand-secrets.json` exists. The login stays in that file and in the login keychain item `Grok Bot Safe Storage`. The snapshot stores the percent and the reset, not the token.

Product > Test runs the pace, billing, and Grok Bot parsing tests.

This project was written on a Linux session, so it has not been compiled here.
