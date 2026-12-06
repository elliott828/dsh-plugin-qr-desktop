#!/usr/bin/env python3
"""Read QR codes and other barcodes out of image files.

    scan.py IMAGE [IMAGE ...] [--json] [--format QRCode]

Exit codes: 0 payload found, 2 images readable but no payload, 3 unusable input or decoder.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff", ".ico"}

# Windows consoles default to a legacy code page; emit UTF-8 so captured output keeps non-ASCII payloads.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def _add_decoder_paths() -> None:
    """Find a vendored zxing-cpp next to this script or in the enclosing project."""
    here = pathlib.Path(__file__).resolve()
    for base in list(here.parents)[:5]:
        for name in ("lib", "vendor"):
            candidate = base / name
            if (candidate / "zxingcpp").is_dir():
                if str(candidate) not in sys.path:
                    sys.path.insert(0, str(candidate))
                return


_add_decoder_paths()

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    print("error: Pillow is required (pip install pillow)", file=sys.stderr)
    raise SystemExit(3)

try:
    import zxingcpp
except ImportError:  # pragma: no cover
    zxingcpp = None


def _read_zxing(img, formats):
    kwargs = dict(try_rotate=True, try_downscale=True, try_invert=True)
    if formats:
        kwargs["formats"] = formats
    return list(zxingcpp.read_barcodes(img, **kwargs))


def _read_opencv(img, _formats):
    import cv2  # noqa: F401  (imported lazily; may be absent)
    import numpy as np

    detector = cv2.QRCodeDetector()
    data, _points, _straight = detector.detectAndDecode(np.array(img.convert("RGB"))[:, :, ::-1])
    return [data] if data else []


def _enhanced(img):
    from PIL import ImageOps

    gray = ImageOps.autocontrast(img.convert("L"))
    yield gray.convert("RGB")
    w, h = img.size
    if max(w, h) < 1400:
        scale = 2 if max(w, h) < 700 else 1.5
        yield gray.resize((int(w * scale), int(h * scale)), Image.LANCZOS).convert("RGB")
    yield ImageOps.invert(img.convert("RGB"))


def decode_file(path: pathlib.Path, formats=None) -> list[dict]:
    with Image.open(path) as im:
        img = im.convert("RGB")

    found: list[dict] = []
    seen: set[str] = set()

    def collect(reader):
        for b in reader(img, formats) or []:
            text = getattr(b, "text", b if isinstance(b, str) else "")
            if not text or text in seen:
                continue
            seen.add(text)
            fmt = getattr(getattr(b, "format", None), "name", "") or ""
            found.append({"file": str(path), "text": text, "format": str(fmt).replace("_", " ")})
        return bool(found)

    if zxingcpp is not None:
        if not collect(_read_zxing):
            for variant in _enhanced(img):
                if collect(lambda v, f: _read_zxing(v, f)):
                    break
    else:
        try:
            collect(_read_opencv)
        except ImportError:
            raise SystemExit("error: no decoder available — install zxing-cpp (pip install zxing-cpp)")
    return found


def _looks_private(img) -> str | None:
    """WeChat/Alipay codes are proprietary; name them instead of guessing."""
    try:
        small = img.convert("RGB")
        small.thumbnail((240, 240))
    except Exception:
        return None
    px = small.load()
    w, h = small.size
    for name, target in (("wechat", (7, 193, 96)), ("alipay", (22, 119, 255))):
        tr, tg, tb = target
        hit = 0
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - tr) <= 36 and abs(g - tg) <= 36 and abs(b - tb) <= 36:
                    hit += 1
        if hit / (w * h) >= 0.02:
            return name
    return None


def _expand(paths: list[str]) -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for raw in paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            files.extend(sorted(q for q in p.iterdir() if q.suffix.lower() in IMAGE_SUFFIXES))
        else:
            files.append(p)
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description="Read barcodes out of image files")
    ap.add_argument("paths", nargs="+", help="image files or directories")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--format", default=None, help="restrict to one symbology, e.g. QRCode")
    args = ap.parse_args()

    formats = None
    if args.format and zxingcpp is not None:
        formats = getattr(zxingcpp.BarcodeFormat, args.format, None)

    files = _expand(args.paths)
    missing = [str(p) for p in files if not p.exists()]
    if missing:
        print("error: no such file: " + ", ".join(missing), file=sys.stderr)
        return 3

    all_hits: list[dict] = []
    unsupported: list[str] = []
    for path in files:
        try:
            hits = decode_file(path, formats)
        except SystemExit:
            raise
        except Exception as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            continue
        if not hits:
            try:
                with Image.open(path) as im:
                    kind = _looks_private(im.convert("RGB"))
                if kind:
                    unsupported.append(f"{path}: {kind} private code (not decodable by any standard reader)")
            except Exception:
                pass
        all_hits.extend(hits)

    if args.json:
        print(json.dumps(all_hits, ensure_ascii=False, indent=2))
    else:
        for hit in all_hits:
            print(hit["text"])
        for note in unsupported:
            print("unsupported: " + note, file=sys.stderr)

    if all_hits:
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
