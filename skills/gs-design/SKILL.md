---
name: gs-design
description: Design graphics and interfaces as a senior designer, using the Gradespace brand by default. Use for social graphics, photographic and print-ready flyers and posters, website and app mockups, landing pages, logos, banners, icons and visual reviews, when the user asks to design or redesign something or to find stock photos with credits.
---

# Design

If the project has `.gradespace/brief.md`, read it first and follow it.

Read `brand.md` beside this file for Gradespace work. For a client's work, find their brand in their repo or site first.

1. **Pin the brief.** What it is, who sees it, where it appears, its exact size and the one thing it must say. Decide sensible defaults instead of asking, unless the answer would change the work. If working inside a repo, read its tokens and components and reuse them. To try versions inside the running app instead of as mockups, use the [`prototype`](../prototype/ui.md) skill, if it is installed.
2. **Have a point of view.** Pick one strong idea and a clear hierarchy, not a generic template. Avoid the usual AI look: purple gradients, floating cards, emoji icons, centred everything and filler slogans.
   **Always make 3 to 4 variants** unless the user asks for a set number or is refining one they already chose. They must be different ideas, in layout, image or message, not one design with changed colours. Show them side by side and label them A, B, C, D with one line on each idea, then say which you recommend and why. Once the user picks, refine only that one and produce the final sizes.

   **Put the options in Studio** so the user can compare them in Gradespace IDE. Save each option as one self-contained file in `.gradespace/studio/<YYYY-MM-DD-short-name>/` in the project: HTML, PNG or PDF. HTML must inline its images and styles, because Studio loads only that one file. Write `studio.json` beside them, with each `file` relative to that folder:

   ```json
   {
     "title": "What this set is",
     "recommended": "B",
     "variants": [
       { "id": "A", "title": "Short name", "note": "One line on the idea", "file": "a.html" }
     ]
   }
   ```

   Add `.gradespace/` to `.git/info/exclude` so it stays out of commits, and still list the options in your reply. A later message may say `Studio pick for ...`, `Studio comment on option ...` or `Studio restore for ...`: treat those as the user's choice, feedback and request, and read `picked` in `studio.json` if unsure. Feedback on `option B v1` is about an earlier version.

   **Revise in the same folder; start a new folder only for a brand-new set.** When feedback changes an option, keep the old version: copy its file to the next free `<id>.v<N>.<ext>` (`b.v1.html` first), append it to that variant's `revisions` (oldest first), then write the new content to the main file and update its `note`. The main file is always the latest. Never delete revision files. `Studio restore for ...` asks the same, with the named version's content as the new latest.

   ```json
   { "id": "B", "title": "Short name", "note": "Bolder headline", "file": "b.html",
     "revisions": [{ "file": "b.v1.html", "note": "first draft, before 'make B bolder'", "createdAt": "2026-11-03T10:00:00Z" }] }
   ```
3. **Build it for real.** Use HTML and CSS rendered to PNG or PDF for graphics, real components for product UI, and existing skills where they fit: `dataviz` for charts, `gs-video` for motion, `gs-present` for slides. Use real assets. Never redraw a logo, and never invent testimonials, client logos, stats or awards. Mark placeholders clearly, in square brackets.
   **Use photographs when the subject is real**, and read `photos.md` beside this file first: it covers finding stock photos with `scripts/stock.py`, choosing them by eye, and the credit every one needs.
   Render with `python3 <this skill>/scripts/render.py design.html -o out.png --size 1080x1350` (add `--scale 2` for a sharp social graphic). It uses the Chrome already installed and reports the real size of what it wrote.
4. **Look at the result before showing it.** Render it and view the image, including at phone width for anything responsive. Check for clipped text, overflow, contrast (WCAG AA), spelling and alignment, then fix what you find. On a photograph, check the words against the busiest part of the picture behind them, not the calmest. If you can't render it, say so.
5. **Deliver** the file path, a preview and a sentence on the choices made. With anything that uses stock, deliver `CREDITS.md` and say which credits must stay visible. For a social post, also give alt text for the image (one or two plain sentences on what it shows and says) and a caption line with the photo credit. Provide each platform size asked for:
   - Instagram 1080x1350 or 1080x1080
   - Story and Reel 1080x1920
   - LinkedIn 1200x627
   - X 1600x900
   - Open Graph 1200x630

To review a design, use the same standards: say what works and what doesn't, with the specific fix.

## Photographic flyers and posters

When the user asks for a realistic, photographic or "hyper realistic" flyer, the photograph is the design. Build the layout around one strong picture instead of decorating a template.

- **One hero photograph**, full bleed or cut to a clear shape, chosen for where the words will sit. Don't tile several small stock photos; it reads as a brochure.
- **Make the words belong to the picture.** Put them over the calm area of the photo, and darken or lighten only that area with a gradient that fades to nothing. Take the accent colour from the photograph (a warm highlight, a product colour), not from a default palette.
- **Grade the photo to the brand** with CSS `filter` (contrast, saturation, a slight warm or cool shift), and add a little film grain over everything (an SVG `feTurbulence` layer at 10 to 20% with `mix-blend-mode: overlay`) so the type and the photograph feel like one print.
- **Keep light consistent** when combining a cut-out with a background: the same direction, a soft contact shadow under the object, and edges that are not razor sharp. If the cut-out can't be made clean with the tools available, use the photo uncut.
- **Type like a poster**: one headline in a strong face at a size that works from two metres, one supporting line, then the practical details (date, place, price, how to book) in a single quiet block. A QR code only if the user supplies the link, with the plain address beside it.
- **Put the photo credit on the artwork** when the licence requires it, small along an edge. Otherwise it goes in the handover.

**Print sizes.** Lay the page out in millimetres at the trim size plus 3 mm bleed on every side, with the background running to the edge of the bleed and nothing important within 5 mm of the trim:

| Format | Trim | With bleed |
| --- | --- | --- |
| A6 flyer | 105 x 148 | 111 x 154 |
| A5 flyer | 148 x 210 | 154 x 216 |
| DL flyer | 99 x 210 | 105 x 216 |
| A4 flyer or poster | 210 x 297 | 216 x 303 |
| A3 poster | 297 x 420 | 303 x 426 |

Render the print file and a proof together: `python3 <this skill>/scripts/render.py flyer.html -o flyer-print.pdf -o flyer-proof.png --mm 154x216 --dpi 300`. Photos need about 300 pixels per inch at the printed size (an A5 hero wants roughly 1800 px across), so check the source is big enough before designing around it. The PDF is RGB with live text; tell the user that a printer who asks for CMYK or outlined fonts can convert it, and give them the trim size and bleed. Deliver a screen version too (the same design at 1080x1350) since most flyers are also posted.

## Run record

When the work is finished, follow `run-record.md` beside this file.
