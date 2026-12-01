ARCWorks Kathana Log Analyzer 1.1.1
===================================
Drop your exported Kathana chat logs in, compare up to 6 sessions side by side.

BUILD (once):
  1. Install Python 3.13 64-bit (tick "Add python.exe to PATH"). Not 3.14/3.15.
  2. Install Inno Setup 6.
  3. Double-click BUILD-PERSONAL.bat -> installer\ARCWorks-Kathana-Log-Analyzer-1.1.1-Setup.exe

USE:
  + Add logs (or drag .txt files in) -> Overview / Compare / Charts / Mobs & Loot.
  Click a log chip to make it the baseline for differences. Save report = HTML file.
  Merge = join several exports of the SAME session (duplicate lines counted once).

NOTES:
  * Rupiah = "[Auto] You gained" + "You earned" Rupiah. Selling to NPC is shown separately.
  * Kills are estimated from Prana rewards (the log has no kill line).
  * Active time skips gaps of 2+ minutes with no fighting/loot.
  * Kathana exports only the last ~1,100 lines, so one export covers about 12-60 min.

All numbers are calculated only from the logs you load. Your in-game results may differ
depending on play style, gear, buffs, map, party, and other game factors.

NEW in 1.1.0 - Auto Export tab
  * Open the in-game ChatLog window and leave it open. Set the Export button KP-style: click Set, hover it for 3 s.
  * Every 10 min (3-12 recommended) it focuses the game, clicks Export, and copies the new file to
    %LOCALAPPDATA%\ARCWorksPH\KathanaLogAnalyzer\sessions\<start time>\ . Gaps between exports are flagged red.
  * Ctrl+E starts/stops. "Analyze this session" merges all exports into one log (overlap counted once).
  * Merge fix: identical lines in the same second (e.g. two equal hits) are no longer dropped.
  * Uses mouse clicks in the game window - you are responsible for following the game's rules.

NEW in 1.1.1 - faster & steadier
  * Installs as a folder (no unpacking to TEMP on every start) - opens much faster.
  * Charts library loads only when you open the Charts tab.
  * Opening it twice just brings the open window to the front.
  * Crash/freeze log: %LOCALAPPDATA%\ARCWorksPH\KathanaLogAnalyzer\logs  (send it to me if it acts up)
  * Results are exactly the same as 1.1.0.
