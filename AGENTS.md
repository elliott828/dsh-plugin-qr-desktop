# Working in this repository

This repository ships two agent skills under `skills/` and a small Windows desktop application at the root.

## Reading codes out of images

When the user supplies an image, a screenshot, or a pasted picture that may contain a QR code, barcode, Data Matrix or Aztec symbol, run:

```
python skills/qr-scan/scripts/scan.py <path> [more paths ...] [--json]
```

- Exit code 0 means a payload was found, 2 means the images are readable but contain no code, 3 means the input or the decoder is unusable.
- Print payloads verbatim. A `WIFI:`, `BEGIN:VCARD` or JSON payload must not be reformatted.
- WeChat mini-program codes and Alipay codes are proprietary; no open decoder reads them. Say so instead of retrying with more preprocessing.

Full instructions live in `skills/qr-scan/SKILL.md`.

## Windows launcher blocked

When a launch fails with "An Application Control policy has blocked this file", "该文件被系统阻止" or "智能应用控制已阻止可能不安全的文件", read `skills/windows-app-control-blocked/SKILL.md` and run:

```
powershell -NoProfile -ExecutionPolicy Bypass -File skills/windows-app-control-blocked/scripts/diagnose.ps1 -Probe
```

Do not rewrite a batch file or retry the same double-click: the block is by file type and trust, not by content.

## The desktop application

`app.py` is a tkinter window (bilingual, auto-detects the system language) for interactive use: paste a screenshot, drop a file, or capture a screen region. The skills do not need it; it is the human-facing front end. On a machine with Smart App Control enabled, launch it through the registered `.qrscan` extension or a direct `pythonw.exe app.py` command, never through a batch file.
