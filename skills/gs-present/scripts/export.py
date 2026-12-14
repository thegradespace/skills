#!/usr/bin/env python3
"""Export an HTML deck to PowerPoint, PDF and slide images, with the Chrome already installed.

Usage:
  python3 export.py deck.html --pptx out/deck.pptx --pdf out/deck.pdf --png out/slides
  python3 export.py deck.html --pptx deck.pptx --font "Jost=Century Gothic" --font "Figtree=Arial"

The deck is one HTML file where every slide is an element with class "slide", all the same
fixed pixel size (1920x1080 is usual), stacked down the page when no script is running.
Speaker notes go in an element with class "notes" inside the slide. `deck.html` beside the
skill is a starting point that already works this way.

  --pptx FILE  A PowerPoint file that also opens in Keynote and Google Slides. Each slide's
               text is real, editable text in the fonts, sizes and colours of the HTML. The
               rest of the slide (photos, shapes, charts) is one picture set as the slide's
               background, so the slide looks the same but those parts can't be moved.
               The first heading becomes the slide title and the notes become speaker notes.
  --pdf FILE   One page per slide, with live text.
  --png DIR    slide-01.png, slide-02.png, ... for checking, thumbnails or posting.
  --scale N    Pixel density of pictures (default 2).
  --font A=B   In the PowerPoint file, use font B wherever the deck uses A. Give this when
               whoever opens the file won't have font A installed. Repeat as needed.
  --wait MS    Time allowed for fonts and images to load (default 5000).

Text stays as a picture, not editable, where it is rotated or transformed, inside an SVG,
filled with a gradient, or inside an element marked data-pptx="image".

Prints JSON: the files written, the slide count and titles, and the fonts the PowerPoint
file asks for. Needs Python 3.8+ and Chrome, Chromium, Edge or Brave (set CHROME_PATH if it
isn't found). With ffmpeg installed the slide backgrounds are stored as JPEG, which makes
the file several times smaller.
"""

import argparse
import concurrent.futures
import datetime
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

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

# Runs inside the page. It lays every slide out at its real size, measures the text, and can
# hide that text (so a screenshot holds everything else) or show one slide alone.
PAGE_SCRIPT = r"""
<style id="gs-export-style">
html.gs-export,html.gs-export body{margin:0!important;padding:0!important;overflow:visible!important;height:auto!important;min-height:0!important}
html.gs-export .slide{position:relative!important;transform:none!important;margin:0!important;inset:auto!important;opacity:1!important;visibility:visible!important;flex:none!important;box-shadow:none!important;border-radius:0!important;break-after:page;break-inside:avoid;animation:none!important;transition:none!important}
html.gs-export .slide *{animation:none!important;transition:none!important}
html.gs-export .notes,html.gs-export [data-export="hide"]{display:none!important}
html.gs-export .slide.gs-off{display:none!important}
html.gs-export .gs-nomark::marker{color:transparent!important}
</style>
<script>
(async function () {
  const params = new URLSearchParams(location.hash.slice(1));
  const only = params.get("only"), hideText = params.get("bg") === "1";
  const root = document.documentElement;
  root.classList.add("gs-export");
  root.classList.remove("present");
  if (document.readyState !== "complete") await new Promise((done) => addEventListener("load", done, { once: true }));
  try { await document.fonts.ready; } catch (e) {}
  const slides = [...document.querySelectorAll(".slide")];
  // Undo any scaling or stacking a presenter script applied to the slides' containers.
  for (const slide of slides) {
    for (let up = slide.parentElement; up && up !== document.body; up = up.parentElement) {
      up.style.setProperty("transform", "none", "important");
      up.style.setProperty("position", "static", "important");
      up.style.setProperty("display", "block", "important");
      up.style.setProperty("width", "auto", "important");
      up.style.setProperty("height", "auto", "important");
      up.style.setProperty("padding", "0", "important");
      up.style.setProperty("margin", "0", "important");
      up.style.setProperty("overflow", "visible", "important");
    }
    if (getComputedStyle(slide).display === "none") slide.style.setProperty("display", "block", "important");
  }

  let listCount = 0;
  const probe = document.createElement("canvas").getContext("2d");
  const known = new Map();
  const generic = { "sans-serif": "Arial", "serif": "Georgia", "monospace": "Courier New", "system-ui": "Arial",
    "-apple-system": "Arial", "blinkmacsystemfont": "Arial", "ui-sans-serif": "Arial", "ui-serif": "Georgia",
    "ui-monospace": "Courier New", "cursive": "Arial", "fantasy": "Arial" };
  function installed(name) {
    if (known.has(name)) return known.get(name);
    const sample = "mmmwwwlliIO0@#Ag 12345";
    let hit = false;
    for (const base of ["monospace", "serif"]) {
      probe.font = "72px " + base; const plain = probe.measureText(sample).width;
      probe.font = '72px "' + name + '", ' + base; if (probe.measureText(sample).width !== plain) hit = true;
    }
    known.set(name, hit); return hit;
  }
  function family(stack) {
    for (const raw of stack.split(",")) {
      const name = raw.trim().replace(/^["']|["']$/g, "");
      if (generic[name.toLowerCase()]) return generic[name.toLowerCase()];
      if (installed(name)) return name;
    }
    return "Arial";
  }
  function colour(value) {
    const m = /rgba?\(([^)]+)\)/.exec(value); if (!m) return { hex: "000000", alpha: 1 };
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return { hex: p.slice(0, 3).map((n) => Math.round(n).toString(16).padStart(2, "0")).join("").toUpperCase(),
      alpha: p.length > 3 ? p[3] : 1 };
  }
  function baked(el, slide) {
    if (el.closest('.notes,svg,script,style,[data-pptx="image"],[aria-hidden="true"]')) return true;
    for (let up = el; up && up !== slide; up = up.parentElement) {
      const cs = getComputedStyle(up);
      if (cs.transform !== "none" || cs.visibility === "hidden" || +cs.opacity === 0 || cs.display === "none") return true;
      if (cs.webkitBackgroundClip === "text" || cs.backgroundClip === "text") return true;
      if (cs.writingMode && cs.writingMode !== "horizontal-tb") return true;
    }
    return false;
  }
  function measure(slide) {
    const frame = slide.getBoundingClientRect();
    const blocks = [];
    (function visit(block) {
      const pieces = [], inner = [];
      (function walk(node) {
        for (const child of node.childNodes) {
          if (child.nodeType === 3) { if (child.nodeValue) pieces.push(child); }
          else if (child.nodeType === 1) {
            if (child.tagName === "BR") { pieces.push(child); continue; }
            const display = getComputedStyle(child).display;
            if (display === "none") continue;
            if (display === "inline" || display === "contents") walk(child); else inner.push(child);
          }
        }
      })(block);
      const texts = pieces.filter((p) => p.nodeType === 3 && p.nodeValue.trim());
      if (texts.length && !baked(texts[0].parentElement, slide)) {
        const style = getComputedStyle(block);
        const keep = style.whiteSpace.startsWith("pre");
        const rects = [];
        for (const node of texts) { const r = document.createRange(); r.selectNodeContents(node); rects.push(...r.getClientRects()); }
        const real = rects.filter((r) => r.width > 0 && r.height > 0);
        if (real.length) {
          real.sort((a, b) => a.top - b.top);
          let lines = 1, bottom = real[0].bottom;
          for (const r of real) { if (r.top > bottom - r.height / 2) { lines++; } bottom = Math.max(bottom, r.bottom); }
          const size = parseFloat(style.fontSize);
          const lead = style.lineHeight === "normal" ? size * 1.2 : parseFloat(style.lineHeight);
          const left = Math.min(...real.map((r) => r.left)), right = Math.max(...real.map((r) => r.right));
          const top = real[0].top - (lead - real[0].height) / 2;
          let x = left, w = right - left;
          if (!inner.length) {  // only text inside: use the element's own text area, so wrapping matches
            const box = block.getBoundingClientRect();
            x = box.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
            w = box.width - parseFloat(style.borderLeftWidth) - parseFloat(style.borderRightWidth)
              - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
            if (w < right - left) { x = left; w = right - left; }
          }
          const runs = [];
          let gap = true;  // true while the text so far ends in a space or a break
          for (const piece of pieces) {
            if (piece.nodeType === 1) { runs.push({ br: true }); gap = true; continue; }
            const cs = getComputedStyle(piece.parentElement);
            let text = piece.nodeValue;
            if (keep) { text = text.replace(/\r/g, ""); }
            else { text = text.replace(/\s+/g, " "); if (gap) text = text.replace(/^ /, ""); }
            if (!text) continue;
            if (cs.textTransform === "uppercase") text = text.toUpperCase();
            else if (cs.textTransform === "lowercase") text = text.toLowerCase();
            else if (cs.textTransform === "capitalize") text = text.replace(/(^|\s)(\S)/g, (m, a, b) => a + b.toUpperCase());
            gap = /\s$/.test(text);
            const c = colour(cs.color);
            const parts = keep ? text.split("\n") : [text];
            parts.forEach((part, i) => {
              if (i) runs.push({ br: true });
              if (part) runs.push({ text: part, font: family(cs.fontFamily), size: parseFloat(cs.fontSize),
                bold: (parseInt(cs.fontWeight, 10) || 400) >= 600, italic: cs.fontStyle !== "normal",
                hex: c.hex, alpha: c.alpha, spacing: cs.letterSpacing === "normal" ? 0 : parseFloat(cs.letterSpacing) });
            });
          }
          while (runs.length && (runs[runs.length - 1].br)) runs.pop();
          if (runs.length && runs[runs.length - 1].text) runs[runs.length - 1].text = runs[runs.length - 1].text.replace(/\s+$/, "");
          let list = null;
          if (style.display === "list-item" && style.listStyleType !== "none" && block.parentElement) {
            const ordered = block.parentElement.tagName === "OL";
            if (!block.parentElement.dataset.gsList) block.parentElement.dataset.gsList = String(++listCount);
            list = { ordered, group: block.parentElement.dataset.gsList, start: ordered ? [...block.parentElement.children].filter((c) => c.tagName === "LI").indexOf(block)
              + (parseInt(block.parentElement.getAttribute("start"), 10) || 1) : 0 };
            if (hideText) block.classList.add("gs-nomark");
          }
          const align = { center: "ctr", right: "r", end: "r", justify: "just" }[style.textAlign] || "l";
          blocks.push({ x: x - frame.left, y: top - frame.top, w, h: lines * lead, lines, lead, align, list, size, runs,
            tag: block.tagName.toLowerCase() });
          if (hideText) for (const node of texts) {
            const span = document.createElement("span");
            span.style.setProperty("color", "transparent", "important");
            span.style.setProperty("-webkit-text-fill-color", "transparent", "important");
            span.style.setProperty("text-shadow", "none", "important");
            node.parentNode.insertBefore(span, node); span.appendChild(node);
          }
        }
      }
      inner.forEach(visit);
    })(slide);
    const notes = [...slide.querySelectorAll(".notes")].map((n) => n.innerText || n.textContent).join("\n").trim();
    const heading = blocks.find((b) => /^h[1-6]$/.test(b.tag)) || null;
    return { width: frame.width, height: frame.height, blocks, notes,
      title: heading ? heading.runs.map((r) => r.text || " ").join("").trim() : "" };
  }
  const data = [];
  slides.forEach((slide, index) => {
    if (only !== null && String(index) !== only) { slide.classList.add("gs-off"); return; }
    data.push(measure(slide));
  });
  window.scrollTo(0, 0);
  const out = document.createElement("pre");
  out.id = "gs-geometry"; out.style.display = "none";
  out.textContent = JSON.stringify({ count: slides.length, slides: data });
  document.body.appendChild(out);
})();
</script>
"""

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
GROUP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
         '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def fail(message):
    sys.exit("export.py: " + message)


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


def chrome(browser, flags, url, timeout=240):
    profile = tempfile.mkdtemp(prefix="gs-export-")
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
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def rels(items):
    body = "".join('<Relationship Id="rId%d" Type="%s/%s" Target="%s"/>' % (i + 1, REL, kind, target)
                   for i, (kind, target) in enumerate(items))
    return HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % body


def theme(name):
    fills = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3
    line = '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:prstDash val="solid"/></a:ln>' * 3
    return HEAD + (
        '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="%s"><a:themeElements>'
        '<a:clrScheme name="Deck"><a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
        '<a:dk2><a:srgbClr val="1F2937"/></a:dk2><a:lt2><a:srgbClr val="F3F4F6"/></a:lt2>'
        '<a:accent1><a:srgbClr val="2563EB"/></a:accent1><a:accent2><a:srgbClr val="F59E0B"/></a:accent2>'
        '<a:accent3><a:srgbClr val="10B981"/></a:accent3><a:accent4><a:srgbClr val="EF4444"/></a:accent4>'
        '<a:accent5><a:srgbClr val="8B5CF6"/></a:accent5><a:accent6><a:srgbClr val="6B7280"/></a:accent6>'
        '<a:hlink><a:srgbClr val="2563EB"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink></a:clrScheme>'
        '<a:fontScheme name="Deck"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
        '<a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
        '<a:fmtScheme name="Deck"><a:fillStyleLst>%s</a:fillStyleLst><a:lnStyleLst>%s</a:lnStyleLst>'
        '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
        '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst>%s</a:bgFillStyleLst>'
        '</a:fmtScheme></a:themeElements></a:theme>' % (name, fills, line, fills))


def placeholder(ident, name, kind, x, y, cx, cy, index=None):
    idx = ' idx="%d"' % index if index is not None else ""
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="%s"%s/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/>'
            '<a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-GB"/></a:p>'
            '</p:txBody></p:sp>' % (ident, name, kind, idx, x, y, cx, cy))


def hang(block):
    """How far a list's text sits to the right of its bullet or number, in CSS pixels."""
    if not block.get("list"):
        return 0
    return block["size"] * (1.05 if block["list"]["ordered"] else 0.72)


def paragraphs(block, pt, emu, fonts):
    """One block of HTML text as a DrawingML paragraph. A <br> starts a new line in the same paragraph."""
    props = ['algn="%s"' % block["align"]]
    bullet = "<a:buNone/>"
    if block.get("list"):
        indent = round(hang(block) * emu)
        props.append('marL="%d" indent="-%d"' % (indent, indent))
        bullet = ('<a:buFont typeface="+mj-lt"/><a:buAutoNum type="arabicPeriod" startAt="%d"/>' % max(1, block["list"]["start"])
                  if block["list"]["ordered"] else '<a:buFont typeface="Arial"/><a:buChar char="•"/>')
    spacing = '<a:lnSpc><a:spcPts val="%d"/></a:lnSpc>' % max(100, round(block["lead"] * pt * 100))
    if block.get("gap"):
        spacing += '<a:spcBef><a:spcPts val="%d"/></a:spcBef>' % round(block["gap"] * pt * 100)
    body = []
    for run in block["runs"]:
        if run.get("br"):
            body.append("<a:br/>")
            continue
        face = escape(fonts(run["font"]), {'"': "&quot;"})
        attrs = 'lang="en-GB" sz="%d" b="%d" i="%d"' % (
            max(100, round(run["size"] * pt * 100)), 1 if run["bold"] else 0, 1 if run["italic"] else 0)
        if run["spacing"]:
            attrs += ' spc="%d"' % round(run["spacing"] * pt * 100)
        alpha = '<a:alpha val="%d"/>' % round(run["alpha"] * 100000) if run["alpha"] < 1 else ""
        body.append(
            '<a:r><a:rPr %s dirty="0"><a:solidFill><a:srgbClr val="%s">%s</a:srgbClr></a:solidFill>'
            '<a:latin typeface="%s"/><a:ea typeface="%s"/><a:cs typeface="%s"/></a:rPr><a:t>%s</a:t></a:r>'
            % (attrs, run["hex"], alpha, face, face, face, escape(run["text"])))
    return "<a:p><a:pPr %s>%s%s</a:pPr>%s</a:p>" % (" ".join(props), spacing, bullet, "".join(body))


def boxes(blocks):
    """Group the blocks into text boxes: the items of one list share a box, so it stays one list."""
    out = []
    for block in blocks:
        last = out[-1] if out else None
        same = (last and block.get("list") and last[-1].get("list")
                and last[-1]["list"]["group"] == block["list"]["group"]
                and abs(last[-1]["x"] - block["x"]) < 2 and block["y"] >= last[-1]["y"] + last[-1]["h"] - 2)
        if same:
            block["gap"] = max(0, block["y"] - (last[-1]["y"] + last[-1]["h"]))
            last.append(block)
        else:
            out.append([block])
    return out


def slide_xml(slide, emu, pt, fonts):
    shapes, title_done = [], False
    for number, group in enumerate(boxes(slide["blocks"])):
        block = group[0]
        x, y = block["x"], block["y"]
        w = max(item["w"] for item in group)
        h = group[-1]["y"] + group[-1]["h"] - y
        indent = hang(block)
        # Other machines measure fonts a little differently, so leave room before the text would wrap.
        slack = max(6.0, w * 0.02)
        if block["align"] == "ctr":
            x, w = x - slack / 2, w + slack
        elif block["align"] == "r":
            x, w = x - slack, w + slack
        else:
            w += slack
        x, w = x - indent, w + indent
        wrap = "none" if len(group) == 1 and block["lines"] == 1 and not block.get("list") else "square"
        is_title = not title_done and re.fullmatch(r"h[1-6]", block["tag"]) is not None
        title_done = title_done or is_title
        ident = number + 2
        if is_title:
            nv = ('<p:nvSpPr><p:cNvPr id="%d" name="Title %d"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
                  '<p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>' % (ident, ident))
        else:
            nv = ('<p:nvSpPr><p:cNvPr id="%d" name="Text %d"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
                  % (ident, ident))
        shapes.append(
            '<p:sp>%s<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr vert="horz" wrap="%s" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="t">'
            '<a:noAutofit/></a:bodyPr><a:lstStyle/>%s</p:txBody></p:sp>'
            % (nv, round(x * emu), round(y * emu), max(1, round(w * emu)), max(1, round(h * emu)), wrap,
               "".join(paragraphs(item, pt, emu, fonts) for item in group)))
    return HEAD + (
        '<p:sld %s><p:cSld><p:bg><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="rId2"/><a:srcRect/>'
        '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg><p:spTree>%s%s</p:spTree></p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>' % (NS, GROUP, "".join(shapes)))


def notes_xml(text):
    paras = "".join("<a:p><a:r><a:rPr lang=\"en-GB\" dirty=\"0\"/><a:t>%s</a:t></a:r></a:p>" % escape(line)
                    for line in (text.split("\n") if text else [""]))
    return HEAD + (
        '<p:notes %s><p:cSld><p:spTree>%s'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/>'
        '</p:cNvSpPr><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>%s</p:txBody></p:sp>'
        '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>' % (NS, GROUP, paras))


def write_pptx(target, slides, pictures, fonts, title):
    wide, high = slides[0]["width"], slides[0]["height"]
    emu = 12192000 / wide          # EMU per CSS pixel, for a slide 13.333 inches wide
    pt = 960 / wide                # points per CSS pixel
    cx, cy = 12192000, round(high * emu)
    count = len(slides)
    level = '<a:lvl1pPr marL="0" indent="0" algn="l"><a:buNone/><a:defRPr sz="%d"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/></a:defRPr></a:lvl1pPr>'
    master = HEAD + (
        '<p:sldMaster %s><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>%s%s%s</p:spTree></p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
        'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '<p:txStyles><p:titleStyle>%s</p:titleStyle><p:bodyStyle>%s</p:bodyStyle><p:otherStyle>%s</p:otherStyle></p:txStyles>'
        '</p:sldMaster>' % (
            NS, GROUP,
            placeholder(2, "Title Placeholder 1", "title", round(cx * .06), round(cy * .08), round(cx * .88), round(cy * .16)),
            placeholder(3, "Text Placeholder 2", "body", round(cx * .06), round(cy * .28), round(cx * .88), round(cy * .6), 1),
            level % 4000, level % 2000, level % 1800))
    layout = HEAD + (
        '<p:sldLayout %s type="titleOnly" preserve="1"><p:cSld name="Title Only"><p:spTree>%s%s</p:spTree></p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>' % (
            NS, GROUP, placeholder(2, "Title 1", "title", round(cx * .06), round(cy * .08), round(cx * .88), round(cy * .16))))
    notes_master = HEAD + (
        '<p:notesMaster %s><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>%s'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/>'
        '</p:cNvSpPr><p:nvPr><p:ph type="sldImg" idx="2"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="685800" y="1143000"/>'
        '<a:ext cx="5486400" cy="3086100"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>'
        '<a:ln w="12700"><a:solidFill><a:prstClr val="black"/></a:solidFill></a:ln></p:spPr></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" sz="quarter" idx="3"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="685800" y="4400550"/>'
        '<a:ext cx="5486400" cy="3600450"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-GB"/></a:p></p:txBody></p:sp></p:spTree></p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
        'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:notesStyle><a:lvl1pPr marL="0" algn="l"><a:defRPr sz="1200"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill>'
        '<a:latin typeface="+mn-lt"/></a:defRPr></a:lvl1pPr></p:notesStyle></p:notesMaster>' % (NS, GROUP))
    presentation = HEAD + (
        '<p:presentation %s saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>%s</p:sldIdLst>'
        '<p:sldSz cx="%d" cy="%d"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>' % (
            NS, "".join('<p:sldId id="%d" r:id="rId%d"/>' % (256 + i, 4 + i) for i in range(count)), cx, cy))
    kinds = sorted({Path(p).suffix.lower().lstrip(".") for p in pictures})
    types = HEAD + (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>%s'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '%s<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        '</Types>' % (
            "".join('<Default Extension="%s" ContentType="image/%s"/>' % (k, "jpeg" if k in ("jpg", "jpeg") else k) for k in kinds),
            "".join(
                '<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
                '<Override PartName="/ppt/notesSlides/notesSlide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
                % (i + 1, i + 1) for i in range(count))))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = HEAD + (
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>%s</dc:title>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified>'
        '</cp:coreProperties>' % (escape(title), now, now))
    app = HEAD + ('<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
                  '<Application>Microsoft Office PowerPoint</Application><Slides>%d</Slides></Properties>' % count)
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as pack:
        pack.writestr("[Content_Types].xml", types)
        pack.writestr("_rels/.rels", rels([("officeDocument", "ppt/presentation.xml"),
                                           ("extended-properties", "docProps/app.xml")]).replace(
            "</Relationships>",
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
            'Target="docProps/core.xml"/></Relationships>'))
        pack.writestr("docProps/core.xml", core)
        pack.writestr("docProps/app.xml", app)
        pack.writestr("ppt/presentation.xml", presentation)
        pack.writestr("ppt/_rels/presentation.xml.rels", rels(
            [("slideMaster", "slideMasters/slideMaster1.xml"), ("notesMaster", "notesMasters/notesMaster1.xml"),
             ("theme", "theme/theme1.xml")] + [("slide", "slides/slide%d.xml" % (i + 1)) for i in range(count)]))
        pack.writestr("ppt/theme/theme1.xml", theme("Deck"))
        pack.writestr("ppt/theme/theme2.xml", theme("Notes"))
        pack.writestr("ppt/slideMasters/slideMaster1.xml", master)
        pack.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels",
                      rels([("slideLayout", "../slideLayouts/slideLayout1.xml"), ("theme", "../theme/theme1.xml")]))
        pack.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
        pack.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels([("slideMaster", "../slideMasters/slideMaster1.xml")]))
        pack.writestr("ppt/notesMasters/notesMaster1.xml", notes_master)
        pack.writestr("ppt/notesMasters/_rels/notesMaster1.xml.rels", rels([("theme", "../theme/theme2.xml")]))
        for i, slide in enumerate(slides):
            n = i + 1
            picture = "bg%d%s" % (n, Path(pictures[i]).suffix.lower())
            pack.write(pictures[i], "ppt/media/" + picture, zipfile.ZIP_STORED)
            pack.writestr("ppt/slides/slide%d.xml" % n, slide_xml(slide, emu, pt, fonts))
            pack.writestr("ppt/slides/_rels/slide%d.xml.rels" % n, rels(
                [("slideLayout", "../slideLayouts/slideLayout1.xml"), ("image", "../media/" + picture),
                 ("notesSlide", "../notesSlides/notesSlide%d.xml" % n)]))
            pack.writestr("ppt/notesSlides/notesSlide%d.xml" % n, notes_xml(slide["notes"]))
            pack.writestr("ppt/notesSlides/_rels/notesSlide%d.xml.rels" % n, rels(
                [("notesMaster", "../notesMasters/notesMaster1.xml"), ("slide", "../slides/slide%d.xml" % n)]))


def main():
    parser = argparse.ArgumentParser(description="Export an HTML deck to PowerPoint, PDF and images.")
    parser.add_argument("html")
    parser.add_argument("--pptx")
    parser.add_argument("--pdf")
    parser.add_argument("--png")
    parser.add_argument("--scale", type=float, default=2)
    parser.add_argument("--font", action="append", default=[])
    parser.add_argument("--wait", type=int, default=5000)
    args = parser.parse_args()
    source = Path(args.html).resolve()
    if not source.is_file():
        fail("no such file: %s" % args.html)
    if not (args.pptx or args.pdf or args.png):
        fail("ask for at least one of --pptx, --pdf or --png.")
    swaps = {}
    for item in args.font:
        if "=" not in item:
            fail('--font must look like "Jost=Century Gothic", not "%s".' % item)
        old, new = item.split("=", 1)
        swaps[old.strip().lower()] = new.strip()
    used = set()

    def fonts(name):
        chosen = swaps.get(name.lower(), name)
        used.add(chosen)
        return chosen

    browser = find_browser()
    text = source.read_text(encoding="utf-8")
    # A copy beside the original, so relative images and fonts still load.
    copy = source.with_name(".%s.export.html" % source.stem)
    wait = "--virtual-time-budget=%d" % args.wait
    work = Path(tempfile.mkdtemp(prefix="gs-deck-"))
    report = {"files": {}}
    try:
        # Mark the page as an export before its own scripts run, so a presenter script can stand down.
        flag = '<script>document.documentElement.classList.add("gs-export")</script>'
        text, marked = re.subn(r"(<head[^>]*>)", lambda m: m.group(1) + flag, text, count=1, flags=re.I)
        if not marked:
            text = flag + text
        copy.write_text(text + PAGE_SCRIPT, encoding="utf-8")
        found = chrome(browser, ["--window-size=1920,1080", wait, "--dump-dom"], copy.as_uri())
        match = re.search(r'<pre id="gs-geometry"[^>]*>(.*?)</pre>', found.stdout.decode("utf-8", "replace"), re.S)
        if not match:
            fail("could not read the deck. %s" % found.stderr.decode("utf-8", "replace")[-300:])
        deck = json.loads(html.unescape(match.group(1)))
        slides = deck["slides"]
        if not slides:
            fail('no slides found. Give every slide class="slide".')
        wide, high = round(slides[0]["width"]), round(slides[0]["height"])
        odd = [i + 1 for i, s in enumerate(slides) if round(s["width"]) != wide or round(s["height"]) != high]
        if odd:
            fail("slides %s are not %dx%d like the first. Give every slide the same fixed size." % (odd, wide, high))
        size = ["--window-size=%d,%d" % (wide, high), "--force-device-scale-factor=%g" % args.scale, wait]

        def shot(job):
            index, background = job
            out = work / ("%s%02d.png" % ("bg" if background else "full", index + 1))
            chrome(browser, size + ["--screenshot=" + str(out)],
                   "%s#only=%d&bg=%d" % (copy.as_uri(), index, 1 if background else 0))
            if not out.exists():
                fail("could not take a picture of slide %d." % (index + 1))
            return out

        jobs = ([(i, True) for i in range(len(slides))] if args.pptx else []) + \
               ([(i, False) for i in range(len(slides))] if args.png else [])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            shots = dict(zip(jobs, pool.map(shot, jobs)))

        if args.png:
            folder = Path(args.png).resolve()
            folder.mkdir(parents=True, exist_ok=True)
            names = []
            for i in range(len(slides)):
                dest = folder / ("slide-%02d.png" % (i + 1))
                shutil.copyfile(shots[(i, False)], dest)
                names.append(str(dest))
            report["files"]["png"] = names
            report["png_size"] = "%dx%d" % png_size(names[0])
        if args.pptx:
            pictures = [shots[(i, True)] for i in range(len(slides))]
            ffmpeg = shutil.which("ffmpeg")
            if ffmpeg:
                smaller = []
                for picture in pictures:
                    jpg = picture.with_suffix(".jpg")
                    done = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(picture), "-q:v", "2",
                                           "-pix_fmt", "yuvj444p", str(jpg)], capture_output=True)
                    smaller.append(jpg if done.returncode == 0 and jpg.exists() else picture)
                pictures = smaller
            target = Path(args.pptx).resolve()
            title = next((s["title"] for s in slides if s["title"]), source.stem)
            write_pptx(target, slides, pictures, fonts, title)
            report["files"]["pptx"] = str(target)
            report["pptx_fonts"] = sorted(used)
            report["pptx_megabytes"] = round(target.stat().st_size / 1e6, 1)
        if args.pdf:
            target = Path(args.pdf).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            style = ("<style>@page{size:%dpx %dpx;margin:0}*{-webkit-print-color-adjust:exact;"
                     "print-color-adjust:exact}</style>" % (wide, high))
            copy.write_text(text + PAGE_SCRIPT + style, encoding="utf-8")
            done = chrome(browser, ["--no-pdf-header-footer", wait, "--print-to-pdf=" + str(target)], copy.as_uri())
            if not target.exists():
                fail("no PDF was written. %s" % done.stderr.decode("utf-8", "replace")[-300:])
            pages = len(re.findall(rb"/Type\s*/Page[^s]", target.read_bytes()))
            report["files"]["pdf"] = str(target)
            report["pdf_pages"] = pages
            if pages != len(slides):
                report["warning"] = "the PDF has %d pages for %d slides; a slide's content overflows its frame." % (
                    pages, len(slides))
        report["slides"] = len(slides)
        report["slide_size"] = "%dx%d" % (wide, high)
        report["titles"] = [s["title"] or "(no heading)" for s in slides]
        report["without_notes"] = [i + 1 for i, s in enumerate(slides) if not s["notes"]]
    finally:
        copy.unlink(missing_ok=True)
        shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
