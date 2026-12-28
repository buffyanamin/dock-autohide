#!/usr/bin/env python3
"""Install, uninstall or inspect the LaunchAgent that controls Dock auto-hide.

Install compiles dock_autohide_agent.swift. The LaunchAgent starts it at login
and keeps it running.

Usage:
  python3 deploy.py install
  python3 deploy.py status
  python3 deploy.py uninstall
"""

import argparse
import os
import plistlib
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "src", "dock_autohide_agent.swift")
AGENT = os.path.join(HERE, "build", "dock_autohide_agent")
LABEL = "local.dock-autohide"
PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")
DOMAIN = f"gui/{os.getuid()}"
TARGET = f"{DOMAIN}/{LABEL}"


def build_agent():
    """Compile to a temporary name, then replace, so a running copy is safe."""
    os.makedirs(os.path.dirname(AGENT), exist_ok=True)
    temporary = AGENT + ".new"
    subprocess.run(
        ["/usr/bin/swiftc", "-O", SOURCE, "-module-name", "dock_autohide_agent",
         "-o", temporary],
        check=True,
    )
    os.replace(temporary, AGENT)


def launchctl(*args):
    return subprocess.run(
        ["/bin/launchctl", *args], capture_output=True, text=True
    )


def main():
    parser = argparse.ArgumentParser(
        description="Manage the LaunchAgent that hides the Dock when the "
                    "built-in display is the main display."
    )
    parser.add_argument("action", choices=["install", "uninstall", "status"])
    parser.add_argument(
        "--log-dir", default="~/Library/Logs",
        help="directory for the log file (default: ~/Library/Logs)",
    )
    args = parser.parse_args()

    if args.action == "status":
        result = launchctl("print", TARGET)
        if result.returncode != 0:
            print(f"{LABEL} is not loaded.")
            return 1
        print(result.stdout.strip())
        return 0

    if args.action == "uninstall":
        launchctl("bootout", TARGET)
        if os.path.exists(PLIST):
            os.remove(PLIST)
        print(f"Removed {LABEL}")
        return 0

    try:
        build_agent()
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"Cannot build dock_autohide_agent: {e}", file=sys.stderr)
        return 1
    log_dir = os.path.abspath(os.path.expanduser(args.log_dir))
    log_file = os.path.join(log_dir, "dock-autohide.log")
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    with open(PLIST, "wb") as f:
        plistlib.dump({
            "Label": LABEL,
            "ProgramArguments": [AGENT],
            "RunAtLoad": True,
            "KeepAlive": True,
            "StandardOutPath": log_file,
            "StandardErrorPath": log_file,
        }, f)

    launchctl("bootout", TARGET)  # Replace an already loaded version.
    # bootout can return before the old process is gone, so retry briefly.
    for _ in range(10):
        result = launchctl("bootstrap", DOMAIN, PLIST)
        if result.returncode == 0:
            break
        time.sleep(0.5)
    if result.returncode != 0:
        print(f"launchctl bootstrap failed: {result.stderr}", file=sys.stderr)
        return 1
    print(f"Installed {LABEL}")
    print(f"Plist: {PLIST}")
    print(f"Log: {log_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
