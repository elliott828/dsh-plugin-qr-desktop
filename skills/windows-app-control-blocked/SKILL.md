---
name: windows-app-control-blocked
description: Use on Windows when launching a script or shortcut fails with "An Application Control policy has blocked this file", "Dangerous file extension from the web", "Windows 已保护你的电脑", "智能应用控制已阻止可能不安全的文件", "该文件被系统阻止", or "此程序被组策略阻止" — typically while running or delivering a .bat, .cmd, .ps1, .lnk, .vbs, .js, .msi, or a freshly built unsigned .exe. Also use before promising a double-click launcher for a local tool, because the machine may not run scripts at all.
---

# Windows blocks the launcher, not your code

Smart App Control (SAC) and WDAC policies reject files by **type and trust**, not by content. Rewriting the batch file, renaming it to `.cmd`, moving it to another folder, or adding a comment changes nothing. The deliverable has to launch a **signed executable** directly.

## Diagnose in three reads

Use `scripts/diagnose.ps1` (read-only) or the same reads by hand:

```
reg query "HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy" /v VerifiedAndReputablePolicyState
Get-ChildItem C:\Windows\System32\CodeIntegrity\CiPolicies\Active
Get-WinEvent -LogName "Microsoft-Windows-CodeIntegrity/Operational" -MaxEvents 10 | Where-Object Id -in 3033,3118
```

- `VerifiedAndReputablePolicyState = 1` means Smart App Control is **enforced** (0 off, 2 evaluation).
- Any `.cip` in `CiPolicies\Active` means a WDAC policy is enforcing something.
- Event 3033 names the file and process that failed the signing level; 3118 is `Smart App Control Block`.

Then probe what the machine actually allows:

```
scripts\diagnose.ps1 -Probe
```

It writes a two-line batch file into `%TEMP%`, tries to start it, and reports allowed or blocked. A batch file blocked even in `%TEMP%` means **no script launcher will ever work** on this machine.

## What still works

| Delivery | Works | Why |
|---|---|---|
| `pythonw.exe app.py` (exe plus arguments) | usually yes | a signed interpreter with good reputation |
| `.bat`, `.cmd`, `.ps1`, `.vbs`, `.lnk` | no | blocked as dangerous extensions |
| unsigned `.exe` from PyInstaller | usually no | no reputation, not signed |
| `cmd.exe /c file.bat` | depends | `cmd.exe` can itself fail the signing level |

## Fix 1 — a user-scope extension that maps to the interpreter

Register a private extension whose open command is the signed interpreter plus the script path. Double-clicking then starts an executable, which the policy allows.

```
reg add "HKCU\Software\Classes\.qrscan" /ve /d "QRScanLauncher" /f
reg add "HKCU\Software\Classes\QRScanLauncher" /ve /d "QR Scan launcher" /f
reg add "HKCU\Software\Classes\QRScanLauncher\DefaultIcon" /ve /d "C:\path\icon.ico,0" /f
reg add "HKCU\Software\Classes\QRScanLauncher\shell\open\command" /ve /d "\"C:\...\pythonw.exe\" \"C:\...\app.py\" \"%1\"" /f
```

Then ship a tiny file with that extension (empty text is fine) next to the app; it becomes the double-click entry point.

Rules for this fix:

- `HKCU` only, one private extension only. Never touch `HKLM`, never hijack `.py`, `.bat`, or another app's association.
- Write the **absolute** path to both the interpreter and the script. A moved folder or a reinstalled interpreter breaks it silently.
- Give the program its own `DefaultIcon` so the file does not look like an unknown type.
- Always hand the user the undo commands: `reg delete "HKCU\Software\Classes\.qrscan" /f` and `reg delete "HKCU\Software\Classes\QRScanLauncher" /f`.
- Verify by launching the file through the shell, not by starting the interpreter yourself — a successful `pythonw app.py` proves nothing about the association.

## Fix 2 — no launcher at all

Give the user one line to paste into `Win+R` or a terminal:

```
"C:\...\pythonw.exe" "C:\...\app.py"
```

This is the fallback whenever the association is unusable (another user account, a network profile, a server without Explorer).

## Fix 3 — turning Smart App Control off

Only when the user explicitly asks, and state the cost first: turning SAC off is **irreversible** — it can be re-enabled only by resetting or reinstalling Windows. Settings → Privacy and security → Windows Security → App and browser control → Smart App Control. A machine managed by an organisation may not expose the toggle; then the policy is out of the user's hands and Fix 1 or 2 is the only path.

## Do not

- Do not rewrite the script and retry the same double-click; the block is by extension and trust, and repeated attempts only pollute the event log.
- Do not suggest "More info → Run anyway": enforced SAC does not offer it.
- Do not claim success from a `Start-Process` that merely returned without an exception; confirm the window exists and the process is alive, and say what remains unverified.
- Do not sign, patch, or repackage system binaries to dodge the policy.
