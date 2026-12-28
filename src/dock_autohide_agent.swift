// Turns Dock auto-hide on when the built-in display is the main display,
// and off when any other display is the main display.
import AppKit
import CoreGraphics
import Foundation

let usage = """
usage: dock_autohide_agent [--once] [--dry-run] [--help]
  (no option)  apply the rule now, then again after every display change
  --once       apply the rule once and exit
  --dry-run    log the decision without changing the Dock
"""

let args = Set(CommandLine.arguments.dropFirst())
if args.contains("--help") { print(usage); exit(0) }
if !args.isSubset(of: ["--once", "--dry-run"]) {
    FileHandle.standardError.write(Data((usage + "\n").utf8))
    exit(2)
}
let dryRun = args.contains("--dry-run")

func log(_ message: String) {
    let f = DateFormatter()
    f.dateFormat = "yyyy-MM-dd HH:mm:ss.SSS"
    print("\(f.string(from: Date())) \(message)")
    fflush(stdout)
}

func runAppleScript(_ command: String) -> NSAppleEventDescriptor? {
    let source = "with timeout of 60 seconds\ntell application \"System Events\" to \(command)\nend timeout"
    var error: NSDictionary?
    let result = NSAppleScript(source: source)?.executeAndReturnError(&error)
    if let error = error {
        log("ERROR AppleScript: \(error[NSAppleScript.errorNumber] ?? "?") \(error[NSAppleScript.errorMessage] ?? "?")")
        return nil
    }
    return result
}

@discardableResult
func applyRule(reason: String) -> Bool {
    let mainID = CGMainDisplayID()
    let wantHidden = CGDisplayIsBuiltin(mainID) != 0
    guard let current = runAppleScript("get autohide of dock preferences")?.booleanValue else { return false }
    log("\(reason): main=\(mainID) builtin=\(wantHidden) autohide=\(current) want=\(wantHidden)")
    if current == wantHidden || dryRun { return true }
    guard runAppleScript("set autohide of dock preferences to \(wantHidden)") != nil else { return false }
    log("set autohide=\(wantHidden)")
    return true
}

if args.contains("--once") { exit(applyRule(reason: "once") ? 0 : 1) }

// One display change fires several callbacks, so wait until they stop.
var pending: DispatchWorkItem?
func scheduleApply() {
    pending?.cancel()
    let item = DispatchWorkItem { applyRule(reason: "display change") }
    pending = item
    DispatchQueue.main.asyncAfter(deadline: .now() + 1.0, execute: item)
}

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let status = CGDisplayRegisterReconfigurationCallback({ _, flags, _ in
    if flags.contains(.beginConfigurationFlag) { return }
    DispatchQueue.main.async { scheduleApply() }
}, nil)
guard status == .success else { log("ERROR callback registration: \(status.rawValue)"); exit(1) }
applyRule(reason: "startup")
app.run()
