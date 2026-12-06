---
name: qr-scan
description: Use when an image, screenshot, or pasted picture may contain a QR code, barcode, Data Matrix or Aztec symbol and its decoded text is needed — links, Wi-Fi credentials, payment strings, vCard text, or an unknown payload. Also use when the user asks what a code contains, asks to read several codes at once, or reports that a code "cannot be scanned" and wants to know why. Does not cover WeChat/Alipay private circular codes, which no standard decoder can read.
---

# Reading codes out of images

One CLI reads every image you give it and prints the decoded payload. It never needs a camera or a network connection.

```
python <skill-dir>/scripts/scan.py path/to/image.png
```

`<skill-dir>` is the base directory reported when this skill was loaded. On Windows the repository copy is `plugin/skills/qr-scan`.

## What it accepts

- Any file Pillow can open: PNG, JPEG, WebP, BMP, GIF, TIFF.
- Several files in one call, and directories (searched one level deep for image files).
- Screenshots of other applications: the code does not need to be centered or clean.
- Several codes in one image: every distinct payload is printed.
- Rotated, mirrored, inverted, low-contrast, small (≥ 100 px), and logo-covered codes are handled, because the reader retries with enhanced variants before giving up.

## Using it

```
scan.py shot.png                 # 0 or more payloads, one per line
scan.py shot.png --json          # structured: [{file, text, format}, ...]
scan.py shots/ --json            # a whole directory
scan.py shot.png --format QRCode # restrict the reader to one symbology
```

Exit codes: `0` at least one payload, `2` images read but no payload found, `3` the file or the decoder is unusable. Read stderr for the reason; stderr carries no payload data.

## Report results to the user

- Give the payload text verbatim. It is often a URL, a `WIFI:` credential string, a `BEGIN:VCARD`, or a JSON document — do not reformat it unless asked.
- When several payloads come back, keep the file→payload mapping and mention the count.
- When the payload is a URL, print it as a Markdown link and do not fetch it unless the user asked what is behind it.
- Never paste a payload containing credentials (Wi-Fi password, token, key) into a log, a commit, or a public place beyond what the user asked for.

## When nothing decodes

Work through these before reporting failure:

1. **Private formats.** A circular code with a green or blue disc and dashes — a WeChat mini-program / personal / group code, or an Alipay code — is proprietary. No open decoder reads it; only the owning app can. Say so plainly instead of suggesting more preprocessing. `scan.py` prints this diagnosis itself when it recognizes the pattern.
2. **Too small.** Below roughly 100 px per side, error correction cannot recover modules. Ask for the original file or a larger screenshot rather than upscaling a thumbnail.
3. **Cropped quiet zone.** A code pasted flush against an image edge, or cropped into its finder squares, often fails. `scan.py` already pads the image; if the symbol itself is cut, ask for the full frame.
4. **Screenshot chrome.** When the user pastes a picture of their own screen, the code may be overlaid by a cursor, a tooltip, or a selection highlight. Ask for a re-crop, or use the desktop app's region capture.

If the image genuinely has no code, say that — do not guess a payload from context.

## Limits

- No camera capture and no live screen reading; this skill reads files only. The companion desktop app (`app.py` in the repository root) adds paste, drag-and-drop, region capture and an opt-in auto-scan that watches every display; reach for it when the user wants something scanned without producing a file first.
- PDF pages are not rasterized. Convert to an image first, or ask the Office/PDF tooling for an image export.
- Barcodes sharing the frame with a QR code are all reported; if the user only wants one, filter by the `format` field from `--json`.
