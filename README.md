# ⚔️ ARCWorks Kathana Log Analyzer

Ever wondered which farming spot *actually* pays better? Drop in your exported Kathana chat logs and find out. Compare up to 6 sessions side by side: Rupiah, Prana, damage, mobs and loot. No spreadsheets, just cards, charts and crowns. 👑

**Status: 1.1.1 is an untested pre-release.** It is in git so the work is not only on one computer. It has not been fully tested, and it is not a release. Do not tag it, publish a GitHub release, or hand the installer to other people yet. Details are in `CHANGELOG.md`.

## What you get
- **Overview**: one card per log with Rupiah, Prana and damage, per-hour and per-24h rates, estimated kills, drops, and quick tips. The best run gets a 🏆.
- **Compare**: see the difference against any log you pick, with a 👑 on the best result for each stat.
- **Charts**: Rupiah and Prana over time, damage per minute, per-hour bars. The chart library loads the first time you open this tab.
- **Mobs & Loot**: damage dealt to and taken from each mob, plus your drops.
- Idle-time detection, best 10-minute window, an "inventory full" warning, and **Save report** to an HTML file you can share with the guild.
- **Merge** joins several exports of the same session. Overlap is counted once. The same line repeated inside one second (two equal hits or drops) is kept.
- **Auto Export** (Windows): leave the in-game chat log window open, show the app where its Export button is, and it can click that button on a timer (default every 10 minutes). New files are copied into a session folder. Ctrl+E starts and stops. Gaps between exports are flagged. "Analyze this session" merges that folder into one log. This moves the mouse inside the game window. You are responsible for following the game's rules.

## Getting your logs
Use the game's chat log export (it saves `.txt` files named like `2026_11_1_0.txt`). Each export keeps only the last ~1,100 lines (about 12–60 minutes of play), so export often during a long session and use **Merge** or Auto Export to join them.

Session copies and the crash log are under `%LOCALAPPDATA%\ARCWorksPH\KathanaLogAnalyzer\`.

## Run it from source
1. Install **Python 3.13 64-bit** and tick "Add python.exe to PATH". (3.14/3.15 won't work yet: `pythonnet`, which pywebview needs on Windows, has no wheels there.)
2. `pip install -r requirements.txt`
3. `python main.py`

On Windows the window uses **Microsoft Edge WebView2**. Install the [WebView2 runtime](https://developer.microsoft.com/microsoft-edge/webview2/) if the window does not appear. A second launch brings the existing window forward.

## Build it (Windows)
1. Install **Python 3.13 64-bit** (as above).
2. Install **Inno Setup 6**.
3. Double-click `BUILD-PERSONAL.bat`. The installer is `installer\ARCWorks-Kathana-Log-Analyzer-1.1.1-Setup.exe`.

The build is a folder of files, not one packed exe, so the installed app does not unpack itself to a temp directory on every start.

Run the tests with `python tests/run_tests.py`. Two checks look for a private `samples\hour1` folder outside this repo and skip themselves when that folder is missing. Trade chat and other players' character names have been removed from `tests/samples`. Timestamped game lines are still there.

## Disclaimer
All numbers are calculated only from the logs you load. Your in-game results may differ depending on play style, gear, buffs, map, party, and other game factors.

This is a fan-made tool and is **not affiliated with Kathana or its publisher**.

## License
MIT © 2026 ARCWorksPH. Includes Chart.js (MIT).
