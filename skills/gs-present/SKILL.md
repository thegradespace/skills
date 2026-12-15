---
name: gs-present
description: Create presentations that make an argument, built once and exported to PowerPoint (also for Keynote and Google Slides), PDF, web slides and images, with stock photos credited where they help. Use for client pitches, training decks, audit and research presentations, conference talks and reports turned into slides.
---

# Presentations

If the project has `.gradespace/brief.md`, read it first and follow it.

Read `brand.md` beside this file for Gradespace decks. For a client deck, use their brand if they asked for it.

If the user names a style or the message has a `Style:` line, read `styles.md` beside this file and use that style with any colour, font or background changes given. Saved styles are in `.gradespace/styles/` or `~/.gradespace/styles/`.

1. **Pin the brief.** Audience, the decision or change you want from them, time available, and where it will be shown or sent. Build the deck once as HTML and export every format from it (step 6), so the user never has to choose up front. Decide sensible defaults instead of asking.
2. **Storyline first.** Write one sentence per slide as a claim, so that reading only the titles tells the whole story. Edit all slide text and speaker notes with [`unslop`](../unslop/SKILL.md). Show this outline first for any deck over about 10 slides. Plan about one slide per minute.
   - **Pitch:** their problem, why it matters now, your approach, proof, what it costs, next step.
   - **Training:** what they'll be able to do, teach, show an example, practise, recap, use it tomorrow.
   - **Audit:** verdict, what's good, ranked risks with evidence, a plan, the decision needed. Use findings from `assess-repo` or `audit-website` when available, and only include verified ones.
   - **Research talk:** the question, why it matters, method, findings, limits, so what.
   **Always offer 3 to 4 directions first** unless the user asks for a set number or has already chosen one. When a style is already chosen, the directions differ in storyline and layout, not in look. Each is a different angle or visual style, shown as a title slide, one content slide and the storyline's main claim. Label them A, B, C, D, and say which you recommend and why. Build the full deck only after the user picks, so nobody pays for three whole decks.

   **Put the options in Studio** so the user can compare them in Gradespace IDE. Save each option as one self-contained file in `.gradespace/studio/<YYYY-MM-DD-short-name>/` in the project: HTML, PNG or PDF, with each direction's sample slides on one page. HTML must inline its images and styles, because Studio loads only that one file. Write `studio.json` beside them, with each `file` relative to that folder:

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

   **Revise in the same folder; start a new folder only for a brand-new set.** When feedback changes an option, copy its file to the next free `<id>.v<N>.<ext>` (`b.v1.html` first) and append `{ "file": "b.v1.html", "note": "what the old version was or the feedback behind the change", "createdAt": "<ISO time>" }` to that variant's `revisions` (oldest first). Then write the new content to the main file and update its `note`. The main file is always the latest. Never delete revision files. `Studio restore for ...` asks the same, with the named version's content as the new latest.
3. **Design each slide.** Start from `deck.html` beside this file and keep its structure: every slide is a `<section class="slide">` of 1920x1080, notes go in `<aside class="notes">`, and the first heading is the slide's title. One idea per slide, with a title that states the point. Show evidence as a chart, table or image instead of bullets. Use `dataviz` for charts, as inline SVG. Put details in the notes, written as what the speaker says.
4. **Use photographs where they carry the point**, not as decoration: a real place, person, product or moment that makes the claim concrete, or a full-slide picture behind a single line at a turning point of the story. Skip them on evidence slides, where the chart is the picture. Read `photos.md` beside this file first, find and download with `scripts/stock.py`, and keep one visual treatment through the deck (all full bleed, or all in the same frame). Every stock photo gets a credit on its slide when the licence requires it and a line on a "Photo credits" slide at the end, which `stock.py credits --format text` writes for you. Give every `<img>` an `alt`.
5. **Never invent** numbers, quotes, client names or results. Mark anything missing as `[needs figure]`. Keep sources on the slide or in the notes.
6. **Export.** One command writes every format from the HTML deck:

   ```
   python3 <this skill>/scripts/export.py deck.html --pptx out/deck.pptx --pdf out/deck.pdf --png out/slides
   ```

   - **PowerPoint** (`.pptx`) opens in PowerPoint, Keynote and Google Slides (upload it to Drive, then Open with Google Slides). Titles, text and lists are real text the user can edit, in the deck's fonts and colours, and the notes are speaker notes. Photos, shapes and charts on each slide are one background picture, so the slide looks the same everywhere but those parts can't be moved; say this when you hand it over. If the user needs to rearrange pictures or edit charts inside PowerPoint, build that deck with the `pptx` skill instead, if it is installed.
   - **Fonts.** The report lists `pptx_fonts`, the fonts the file asks for. If the people opening it won't have one, swap it with `--font "Jost=Century Gothic"` (the fallbacks are in `styles.md`), then check the slides still fit.
   - **PDF** for sending and printing, one page per slide. **PNG** slides for checking, for a document or for posting. The HTML deck itself presents from a browser or a link: arrow keys move, F is full screen, N shows notes.
   - For a handout, export the PDF and write a one-page summary of the storyline to go with it, instead of printing the slides six to a page.
7. **Check before delivering.** Look at every exported PNG, not just the first. Fix overflow, overlaps, small text (nothing under about 18pt in a live deck, which is 36 px on these slides), weak contrast, words over the busy part of a photo, and titles that don't state a point. Read the export report: the slide count and titles should match the storyline, `without_notes` lists slides that still need notes, and a `warning` means a slide's content overflows its frame. If you can't render it, say so.

Deliver the files, the title-only storyline, the credits (`CREDITS.md`) and anything the user must supply. Say how long it runs at about a minute a slide.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.

## Run record

When the work is finished, follow `run-record.md` beside this file.
