#!/usr/bin/env python3
"""Test the installed dock-autohide agent by switching the main display.

Needs an external display, with the built-in display as the main display.
The external display becomes main for a few seconds, then macOS restores the
arrangement.

Usage:
  python3 tests/live_test.py
  python3 tests/live_test.py --side-by-side
"""

import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "switch_main_display.swift")
HELPER = os.path.join(os.path.dirname(HERE), "build", "switch_main_display")
LABEL = f"gui/{os.getuid()}/local.dock-autohide"


def output(*command):
    return subprocess.run(command, capture_output=True, text=True).stdout.strip()


def state():
    """Return (built-in display is main, auto-hide is on)."""
    main = [line for line in output(HELPER, "--list").splitlines()
            if "main=true" in line]
    hidden = output("/usr/bin/defaults", "read", "com.apple.dock", "autohide")
    return bool(main) and "builtin=true" in main[0], hidden == "1"


def wait_for(expected, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if state() == expected:
            return True
        time.sleep(0.25)
    return False


def main():
    parser = argparse.ArgumentParser(
        description="Test the installed agent by making the external display "
                    "the main display for a few seconds."
    )
    parser.add_argument("--side-by-side", action="store_true",
                        help="also place the displays side by side meanwhile")
    parser.add_argument("--timeout", type=float, default=8, metavar="SECONDS",
                        help="wait for each expected Dock state (default: 8)")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 50:
        parser.error("--timeout must be 1 to 50")

    if "state = running" not in output("/bin/launchctl", "print", LABEL):
        print("The agent is not running. Run deploy.py install first.")
        return 2
    os.makedirs(os.path.dirname(HELPER), exist_ok=True)
    subprocess.run(["/usr/bin/swiftc", "-O", SOURCE, "-o", HELPER], check=True)
    if "builtin=false" not in output(HELPER, "--list"):
        print("No external display is connected.")
        return 2
    if state() != (True, True):
        print("Start with the built-in display as main and auto-hide on.")
        return 2

    command = [HELPER, str(args.timeout + 2)]
    if args.side_by_side:
        command.append("--side-by-side")
    helper = subprocess.Popen(command, stdout=subprocess.DEVNULL)
    try:
        shown = wait_for((False, False), args.timeout)
        print(f"{'PASS' if shown else 'FAIL'}: external main, Dock shown")
        if shown:
            print(output(HELPER, "--list"))
    finally:
        helper.terminate()  # macOS restores the arrangement when it exits.
        helper.wait()
    hidden = wait_for((True, True), args.timeout)
    print(f"{'PASS' if hidden else 'FAIL'}: built-in main, Dock hidden")
    return 0 if shown and hidden else 1


if __name__ == "__main__":
    sys.exit(main())
