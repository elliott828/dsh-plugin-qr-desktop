# QR code scanner

Two skills for reading 2D codes out of images and for getting a local tool to launch on a locked-down Windows machine.

## qr-scan

Reads QR codes, Data Matrix, Aztec, PDF417 and common 1D barcodes from image files, without a camera and without a network call.

```
python skills/qr-scan/scripts/scan.py shot.png
```

- Accepts one file, several files, or a directory.
- Returns every distinct payload in an image, so multi-code screenshots need no cropping.
- Retries with a contrast-enhanced, upscaled and inverted variant before giving up, which covers rotated, screenshot-blurred and logo-covered codes.
- Names WeChat mini-program codes and Alipay codes as proprietary instead of reporting a generic failure; no open decoder can read those.

Requires Python 3.9 or newer and Pillow. The zxing-cpp decoder ships inside `skills/qr-scan/lib`; when it is absent the script falls back to an installed zxing-cpp or OpenCV.

## windows-app-control-blocked

Guidance and a read-only diagnostic for the failure mode where double-clicking a `.bat`, `.cmd`, `.ps1` or `.lnk` produces "An Application Control policy has blocked this file" or "智能应用控制已阻止可能不安全的文件".

```
powershell -NoProfile -ExecutionPolicy Bypass -File skills/windows-app-control-blocked/scripts/diagnose.ps1 -Probe
```

Prints the Smart App Control state, the enforcing WDAC policies, the recent CodeIntegrity block events, and whether a batch file can start at all. It changes no setting and writes only a temporary probe file that it deletes.

The skill body carries the three working fixes: a user-scope file-extension association to a signed interpreter, a direct interpreter command for Win+R, and — with the user's explicit consent, because it is irreversible — turning Smart App Control off.

## 中文说明

- **qr-scan**：从图片里读二维码/条码，支持单文件、多文件、整个目录；会重试增强、放大、反色，能读倾斜、带 logo、截图模糊的码。微信小程序码与支付宝码是私有格式，会直接告知而不是报"识别失败"。依赖 Python 3.9+ 与 Pillow，解码库随包附带。
- **windows-app-control-blocked**：诊断"智能应用控制拦截 .bat/.lnk"的问题。只读脚本，打印策略状态、拦截事件，并可测试批处理能否启动；技能正文给出三种可行方案（用户级扩展名关联、Win+R 直接调解释器、以及在用户明确同意下关闭智能应用控制）。

## Limits

- No camera capture, no live screen reading, no PDF rasterization.
- The launcher guidance targets Windows 10/11 with Smart App Control or WDAC; on a machine without those policies a normal shortcut is fine.
