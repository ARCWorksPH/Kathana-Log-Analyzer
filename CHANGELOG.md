# Changelog

The numbers on screen (Rupiah, Prana, damage, kills) are still calculated the same way as 1.0.0. What changed is merging, a new Windows auto-export helper, and how the app starts and reports crashes.

## 1.1.1 — Unreleased / untested

Not a release. This is the local folder from November 2, 2026, saved here so it is not only on one PC. It has not been fully tested. Do not tag it, publish a GitHub release, or give the installer to other people yet.

1.1.0 was never committed on its own. This snapshot contains both the auto-export work (described below as 1.1.0 in the local notes) and the 1.1.1 startup work.

### Auto Export (Windows)

A new **Auto Export** tab can press the game's own Export button for you.

- You leave the in-game chat log window open. You show the app where the Export button is: click Set, then hover that button for 3 seconds. The spot is remembered as a fraction of the game window, so it still lines up if you move the window.
- On a timer (default every 10 minutes, 3–12 recommended, minimum 3) it brings the game to the front, clicks that spot, and waits for a new or rewritten `.txt` in the chat log folder. The default folder is the Steam `userdata\chatlog` path.
- Each file is copied to `%LOCALAPPDATA%\ARCWorksPH\KathanaLogAnalyzer\sessions\<start time>\export_01.txt`, `export_02.txt`, and so on.
- It warns when the timestamps of those files do not overlap (a gap). Ctrl+E starts and stops the timer while the app is open. "Analyze this session" merges the copies into one log. You can also load an older session folder.
- The mouse really moves, and the click really lands in the game. You are responsible for following the game's rules. On Linux and macOS the tab is visible, but the click engine does nothing useful (`Windows only`).

### Merge

Identical lines in the same second are no longer thrown away. Overlap between two exports is still counted once. A line that really happens twice in one export (two equal hits, or the same "inventory full" line twice in that second) is kept up to the highest count found in any single file. Untimestamped chat is kept once.

### Startup, logs, and the installer (the 1.1.1 notes)

- The build is a folder of files, not one packed exe. It no longer unpacks itself into a temp directory on every launch. The local notes say this starts faster.
- Chart.js (about 200 KB) loads the first time you open the Charts tab or save a report, not at startup.
- Opening the app when it is already running brings that window to the front instead of starting a second copy. This is Windows-only.
- Crashes and a frozen window are written under `%LOCALAPPDATA%\ARCWorksPH\KathanaLogAnalyzer\logs\` (`app.log` and `faulthandler.log`). JavaScript errors are sent there too.
- Settings are saved by writing a temp file and then replacing the real file, so a crash mid-save is less likely to leave a broken `settings.json`.
- Closing the app stops auto-export and the hotkey, then exits without waiting on stuck window threads.

### Samples and version labels

- `tests/samples` has nine exports. Trade chat and other players' character names were removed before this was published. Untimestamped chat lines were deleted. Timestamped game lines were kept, so Rupiah, Prana, damage, and the event count match the original logs. On a party-loot line the other player's name is `Player`. Six timestamped chat lines are `Player: .`, because deleting them would have changed the event count.
- The window, the saved HTML report, the build script, and `README.txt` say 1.1.1.

## 1.0.0 — 2026-11-01

First version on `main`.

- Desktop window (pywebview) for up to six Kathana chat logs.
- Overview, Compare, Charts, and Mobs & Loot.
- Rupiah, Prana, damage, estimated kills (one per Prana line), idle gaps of 2 minutes or more, best 10-minute window, inventory-full warning, and an HTML report.
- Merge kept one copy of any identical timestamped line, which could under-count two real events in the same second.
- One-file Windows build via PyInstaller and an Inno Setup installer.
- Four sanitized sample logs, with player chat and names removed.
