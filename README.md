# dock-autohide

Turns Dock auto-hide on when the MacBook's built-in display is the main display,
and off when any other display is the main display.

## Files

- `src/dock_autohide_agent.swift`: waits for macOS display-change notifications
  and sets auto-hide through System Events. It does not poll. Run it with
  `--help` to see the `--once` and `--dry-run` options.
- `deploy.py`: compiles the agent into `build/` and installs, removes or shows
  the LaunchAgent `local.dock-autohide`.
- `tests/live_test.py`: tests the installed agent by switching the main display.
- `tests/switch_main_display.swift`: the helper that `live_test.py` compiles and
  uses to switch the main display temporarily.

## Deployment

Compiling needs Apple's Command Line Tools or Xcode.

```sh
python3 deploy.py install
python3 deploy.py status
python3 deploy.py uninstall
```

The log is `~/Library/Logs/dock-autohide.log`.

If macOS asks whether `dock_autohide_agent` may control System Events, allow it.
Without that permission the agent logs an AppleScript error and leaves the Dock
unchanged. macOS may ask again after `install` rebuilds a changed agent.

## Test

Connect an external display, make the built-in display main, install the agent,
then run:

```sh
python3 tests/live_test.py
```

The external display becomes the main display for a few seconds, so windows may
move. macOS restores the arrangement when the helper exits.

## Behavior

- The agent applies the rule at login and 1 second after the last notification
  of a display change.
- If you toggle auto-hide by hand, your setting lasts until the next display
  change or login.
- The agent does not choose which screen shows the Dock. On macOS 15.8.2, with
  the external display arranged above the built-in one and set as main, the Dock
  appeared on the built-in screen. With the two side by side, it appeared on the
  external display.
- If you move this folder, run `deploy.py install` again, because the
  LaunchAgent stores absolute paths.
