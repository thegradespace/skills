#!/usr/bin/env python3
"""Render an HTML design to PNG or PDF at an exact size, with the Chrome already installed.

Usage:
  python3 render.py flyer.html -o flyer.png --size 1080x1350
  python3 render.py flyer.html -o flyer@2x.png --size 1080x1350 --scale 2
  python3 render.py flyer.html -o print.pdf -o proof.png --mm 154x216 --dpi 300
  python3 render.py sticker.html -o sticker.png --size 800x800 --transparent

  --size WxH   the design's size in CSS pixels (the size the HTML is laid out at)
  --mm WxH     the same in millimetres, for print. Include the bleed: A5 with 3 mm bleed
               on every side is 154x216. PNGs come out at --dpi (default 300).
  --scale N    PNG pixel density for --size (default 1; 2 for sharp social graphics)
  -o FILE      .png or .pdf; repeat it for several outputs. A PDF is one page of exactly
               the given size, with live text and vector shapes.
  --wait MS    time allowed for fonts and images to load (default 4000)

Prints JSON with each file's real pixel size or page count, so check it against what you
asked for. Colours are RGB; a printer that needs CMYK converts the PDF, so say so on handover.

Needs Python 3.8+ and Chrome, Chromium, Edge or Brave. Set CHROME_PATH if it isn't found.
"""

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

BROWSERS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"]


def fail(message):
    sys.exit("render.py: " + message)


def find_browser():
    chosen = os.environ.get("CHROME_PATH")
    if chosen:
        return chosen if os.path.exists(chosen) else fail("CHROME_PATH does not exist: " + chosen)
    local = os.environ.get("LOCALAPPDATA")
    extra = [os.path.join(local, r"Google\Chrome\Application\chrome.exe")] if local else []
    for path in BROWSERS + extra:
        if os.path.exists(path):
            return path
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return found
    fail("no Chrome, Chromium, Edge or Brave found. Install one or set CHROME_PATH.")


def pair(text, what):
    match = re.fullmatch(r"\s*([\d.]+)\s*[xX×]\s*([\d.]+)\s*", text)
    if not match:
        fail("%s must look like 1080x1350, not '%s'." % (what, text))
    return float(match.group(1)), float(match.group(2))


def chrome(browser, flags, url, timeout=180):
    profile = tempfile.mkdtemp(prefix="gs-render-")
    command = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
               "--no-default-browser-check", "--disable-extensions", "--allow-file-access-from-files",
               "--user-data-dir=" + profile] + flags + [url]
    try:
        return subprocess.run(command, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        fail("the browser took longer than %d seconds." % timeout)
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        fail("%s is not a PNG." % path)
    return struct.unpack(">II", head[16:24])


def main():
    parser = argparse.ArgumentParser(description="Render HTML to PNG or PDF at an exact size.")
    parser.add_argument("html")
    parser.add_argument("-o", "--out", action="append", required=True)
    parser.add_argument("--size")
    parser.add_argument("--mm")
    parser.add_argument("--scale", type=float, default=1)
    parser.add_argument("--dpi", type=float, default=300)
    parser.add_argument("--transparent", action="store_true")
    parser.add_argument("--wait", type=int, default=4000)
    args = parser.parse_args()

    source = Path(args.html).resolve()
    if not source.is_file():
        fail("no such file: %s" % args.html)
    if bool(args.size) == bool(args.mm):
        fail("give the design's size with --size WxH (pixels) or --mm WxH (millimetres).")
    if args.mm:
        wide_mm, high_mm = pair(args.mm, "--mm")
        wide, high, scale = wide_mm * 96 / 25.4, high_mm * 96 / 25.4, args.dpi / 96
        page = "%.3fmm %.3fmm" % (wide_mm, high_mm)
    else:
        wide, high = pair(args.size, "--size")
        scale = args.scale
        page = "%.3fpx %.3fpx" % (wide, high)
    wide_px, high_px = round(wide), round(high)
    browser = find_browser()
    done = []
    for out in args.out:
        target = Path(out).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        kind = target.suffix.lower()
        if kind == ".png":
            flags = ["--window-size=%d,%d" % (wide_px, high_px), "--force-device-scale-factor=%g" % scale,
                     "--virtual-time-budget=%d" % args.wait, "--screenshot=" + str(target)]
            if args.transparent:
                flags.append("--default-background-color=00000000")
            result = chrome(browser, flags, source.as_uri())
            if not target.exists():
                fail("no PNG was written. %s" % result.stderr.decode("utf-8", "replace")[-400:])
            got = png_size(target)
            want = (round(wide_px * scale), round(high_px * scale))
            done.append({"file": str(target), "width": got[0], "height": got[1],
                         "as_asked": abs(got[0] - want[0]) <= 1 and abs(got[1] - want[1]) <= 1})
        elif kind == ".pdf":
            # A copy beside the original, so relative images and fonts still load, with the page size set.
            copy = source.with_name(".%s.render.html" % source.stem)
            style = ("<style>@page{size:%s;margin:0}html,body{margin:0}"
                     "*{-webkit-print-color-adjust:exact;print-color-adjust:exact}</style>" % page)
            copy.write_text(source.read_text(encoding="utf-8") + style, encoding="utf-8")
            try:
                result = chrome(browser, ["--no-pdf-header-footer", "--virtual-time-budget=%d" % args.wait,
                                          "--print-to-pdf=" + str(target)], copy.as_uri())
            finally:
                copy.unlink(missing_ok=True)
            if not target.exists():
                fail("no PDF was written. %s" % result.stderr.decode("utf-8", "replace")[-400:])
            pages = len(re.findall(rb"/Type\s*/Page[^s]", target.read_bytes()))
            done.append({"file": str(target), "pages": pages, "page_size": page, "as_asked": pages == 1})
        else:
            fail("-o must end in .png or .pdf, not '%s'." % target.name)
    print(json.dumps({"rendered": done}, indent=2))
    if not all(item["as_asked"] for item in done):
        sys.exit("render.py: an output is not the size asked for. Check the design fits %s exactly." % page)


if __name__ == "__main__":
    main()
