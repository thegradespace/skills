# Presentation styles

Six built-in styles. The user picks one by name ("Bold style", or a `Style:` line from the Gradespace IDE picker) and may change its colours, fonts or background. Without a choice, use **Gradespace** for Gradespace work and offer directions as usual for anything else.

## Reading a choice

The IDE picker adds one line to the message, for example:

```
Style: Bold · accent #FF5A4E · second #FFD23F · heading font Futura · body font Avenir Next · background #111018
```

Start from the named style and replace only what the line gives. Words work too ("Classic but with a navy background"). A saved style lives in `.gradespace/styles/<name>.md` in the project, or `~/.gradespace/styles/<name>.md` for all projects: read it when the user names it. When the user says "save this look as <name>", write that file in the same format as a style below.

When a style is chosen, skip offering different visual directions; offer different storylines or layouts instead, all in that style.

## Keep it readable after changes

Body text and its background must keep at least 4.5:1 contrast, and large headings 3:1. If a requested colour breaks that, keep the colour for accents and say what you changed. If a font isn't installed on the machine that will present (for PowerPoint) or can't be embedded (for HTML), use the fallback listed and say so.

## The styles

### Gradespace
- Background `#F6F7FB`, cards `#FFFFFF`, text `#14162B`, secondary `#4A4F66`
- Accent `#241AD0`, second accent `#F5A524` (sparingly)
- Headings Jost 600, tightly tracked (fallback Century Gothic, Avenir Next). Body Figtree (fallback Avenir Next, Segoe UI)
- Lots of space, thin lines, no gradients. See `brand.md` for logos.

### Modern
- Background `#FFFFFF`, cards `#F4F6F6`, text `#0E1111`, secondary `#505858`
- Accent `#0F9D8A`, second accent `#0E1111`
- Headings and body Helvetica Neue / Inter 700 and 400, tracked tight (fallback Segoe UI, Arial)
- One big number per data slide; short titles; left-aligned grid. Pitches and product decks.

### Bold
- Background `#111018`, cards `#1D1B27`, text `#FFFFFF`, secondary `#C9C5D6`
- Accent `#FF5A4E`, second accent `#FFD23F`
- Headings Avenir Next Condensed / Futura 800 (fallback Impact, Arial Black). Body Avenir Next (fallback Segoe UI)
- Big claims, few words, full-bleed images. Talks that need to grab a room.

### Classic
- Background `#FBF8F1`, cards `#FFFFFF`, text `#1F2A24`, secondary `#55605A`
- Accent `#1E5A43`, second accent `#B08A3E`
- Headings and body Georgia 700 and 400 (fallback Times New Roman)
- Centred title slides, ruled tables, calm pacing. Boards, funders, policy.

### Minimal
- Background `#FFFFFF`, text `#111111`, secondary `#8A8A8A`
- Accent `#111111`, second accent `#BBBBBB`
- Headings Helvetica Neue Light 300, body Helvetica Neue (fallback Segoe UI Light, Arial)
- One line per slide, lots of white space, almost no charts. Keynotes where the speaker carries it.

### Academic
- Background `#FFFFFF`, cards `#F3F5F9`, text `#16213A`, secondary `#4E5A73`
- Accent `#1D3A6E`, second accent `#A23B3B`
- Headings and body Charter / Iowan Old Style 700 and 400 (fallback Georgia)
- Numbered figures and tables, a source line on every evidence slide, references slide at the end. Conferences, seminars and vivas.
