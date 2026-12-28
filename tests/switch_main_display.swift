// Test helper: makes the external display the main display for N seconds.
// Uses the forAppOnly scope, so macOS restores the layout when this process exits.
import AppKit
import CoreGraphics
import Foundation

var args = Array(CommandLine.arguments.dropFirst())
let sideBySide = args.contains("--side-by-side")
args.removeAll { $0 == "--side-by-side" }
if args.contains("--help") || args.count != 1 {
    print("usage: switch_main_display (--list | SECONDS [--side-by-side])")
    print("  --side-by-side  put the other displays right of the external one, bottoms aligned")
    exit(args.contains("--help") ? 0 : 2)
}
var ids = [CGDirectDisplayID](repeating: 0, count: 16)
var count: UInt32 = 0
CGGetActiveDisplayList(16, &ids, &count)
let displays = Array(ids.prefix(Int(count)))
if args[0] == "--list" {
    for d in displays {
        print("id=\(d) builtin=\(CGDisplayIsBuiltin(d) != 0) main=\(CGDisplayIsMain(d) != 0) bounds=\(CGDisplayBounds(d))")
    }
    // The bottom inset is the height the Dock reserves; it is near 0 when auto-hidden.
    for s in NSScreen.screens {
        print("screen \(s.localizedName): bottomInset=\(s.visibleFrame.minY - s.frame.minY)")
    }
    exit(0)
}
guard let seconds = Double(args[0]), seconds > 0, seconds <= 60 else { print("SECONDS must be 1-60"); exit(2) }
guard let target = displays.first(where: { CGDisplayIsBuiltin($0) == 0 }) else { print("no external display"); exit(1) }
let shift = CGDisplayBounds(target).origin
var config: CGDisplayConfigRef?
guard CGBeginDisplayConfiguration(&config) == .success else { print("begin failed"); exit(1) }
for d in displays {
    let b = CGDisplayBounds(d)
    var x = b.minX - shift.x, y = b.minY - shift.y
    if sideBySide && d != target {
        x = CGDisplayBounds(target).width
        y = CGDisplayBounds(target).height - b.height
    }
    let e = CGConfigureDisplayOrigin(config, d, Int32(x), Int32(y))
    if e != .success { print("origin failed \(e.rawValue)"); CGCancelDisplayConfiguration(config); exit(1) }
}
let e = CGCompleteDisplayConfiguration(config, .forAppOnly)
print("switch result=\(e.rawValue), main=\(CGMainDisplayID())"); fflush(stdout)
Thread.sleep(forTimeInterval: seconds)
print("exiting; macOS restores the layout")
