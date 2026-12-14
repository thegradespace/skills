---
name: gs-video
description: Make and edit video as a careful editor, in one workflow that cuts real footage with FFmpeg, adds titles, captions and motion graphics with HyperFrames, makes data-driven or batch versions with Remotion, and shows the cuts in Studio to compare. Use when the user asks to cut, trim, join, resize, reframe, caption, subtitle, add titles, lower thirds, music or stock footage, fix sound, speed up, compress or convert a video, or to make a social clip, reel, short, promo, explainer or GIF.
---

# Video

If the project has `.gradespace/brief.md`, read it first and follow it.

Keep the user's originals untouched, show options in Studio, and check every render before calling it done.

## The workflow

Every video goes through the same stages. Use only the tools a stage needs.

| Stage | Tool | What it does |
| --- | --- | --- |
| 1. Plan | this skill | The brief, the beats, and for each beat: footage, graphic or both |
| 2. Footage | FFmpeg | Cut, join, reframe, grade, fix sound. Stock footage and music if needed, with credits |
| 3. Graphics | HyperFrames | Titles, lower thirds, animated captions, end cards, whole motion-graphic scenes |
| 3b. Versions | Remotion | The same graphic rendered many times from data: a name per person, a price per region, a chart from a file |
| 4. Assemble | FFmpeg | Lay the graphics over the footage, mix the sound, encode each size |
| 5. Check and deliver | this skill | Frames, loudness, safe zones, credits, Studio |

**Which tool for graphics.** HyperFrames is the default: the graphic is an HTML page, quick to write and quick to render. If the hyperframes skills are installed, read `hyperframes` before writing a composition and follow it. Use Remotion instead when the graphic is driven by data or must be rendered in many versions, when the project already has Remotion or React components to reuse, or when the user asks for it. One video can use both. A video with no footage at all (a pure motion-graphics piece) is made in HyperFrames from start to finish; come back here for the final check and delivery.

## 1. Check the tools

Run `ffmpeg -version` and `ffprobe -version`. If either is missing, ask before installing:

- macOS: `brew install ffmpeg`
- Windows: `winget install --id Gyan.FFmpeg -e`, then open a new terminal
- Linux: the distro package, such as `sudo apt install ffmpeg`

Graphics need Node.js 22 or newer: HyperFrames runs as `npx hyperframes`, with nothing to install first. Remotion is installed per project (see Graphics below). Before using Remotion for a client or employer, check its licence: it is free for individuals, non-profits and companies of up to three people, and larger companies need a paid company licence.

Captions from speech need a transcriber. Use `whisper-cli` (whisper.cpp) or `whisper` (openai-whisper) if one is installed; otherwise ask the user to install one or to give you the words. Never invent what someone said.

## 2. Pin the brief

Find out, or decide sensible defaults for: the source files, where it will be posted, the length, the aspect ratio, captions or not, music or not, and the one moment that must be in it. Platform defaults:

| Where | Size | Notes |
| --- | --- | --- |
| Reels, TikTok, Shorts | 1080x1920 (9:16) | Keep text out of the top 250 px and bottom 400 px |
| Instagram or LinkedIn feed | 1080x1350 (4:5) or 1080x1080 | |
| YouTube, X, websites | 1920x1080 (16:9) | |

Inspect each source first: `ffprobe -v error -show_entries format=duration:stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -of json "<file>"`. Note rotation, variable frame rate and whether there is audio.

## 3. Make 2 or 3 real options

Options must differ in idea, not just settings: a different opening moment, pacing, framing or caption style. Put them in Studio:

- Save each as an MP4 in `.gradespace/studio/<YYYY-MM-DD-short-name>/` in the project (`a.mp4`, `b.mp4`, ...), with `studio.json` beside them in the same format as the gs-design skill (`title`, `recommended`, `variants` with `id`, `title`, `note`, `file`). Add `.gradespace/` to `.git/info/exclude`.
- Work on copies or write new files. Never overwrite or delete a source file.
- Keep each option under about 200 MB. For long or 4K footage, show a 720p preview in Studio and render the full-quality file once the user picks.
- Revisions follow gs-design: copy the old file to `<id>.v<N>.mp4`, add it to that variant's `revisions`, then write the new cut to the main file. Studio comments on video arrive with a time, such as `at 0:12`; treat that time as the spot to change.

## 4. Recipes

Encode for playback everywhere unless asked otherwise: `-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart`. Quote every path; Windows paths need double quotes, and filter paths need forward slashes with the drive colon escaped (`C\:/Users/...`).

- **Trim, frame accurate:** `ffmpeg -ss 00:00:12.5 -to 00:00:27 -i in.mp4 <encode> out.mp4`. Use `-c copy` only for rough cuts on keyframes.
- **Join clips:** re-encode each to the same size, frame rate and audio rate first, then use the concat demuxer (`-f concat -safe 0 -i list.txt -c copy`). For mixed sources use the `concat` filter instead.
- **Reframe to 9:16 by cropping:** `-vf "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920"`. Move the crop's x so the subject stays in frame; check frames to confirm.
- **Fit without cropping:** `-vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black"`, or use a blurred copy of the clip as the background.
- **Captions:** write an `.srt` from the transcript (at most 2 lines of about 32 characters each). Always offer the `.srt` file too. To burn them into the picture:
  - First check the build has the filter: `ffmpeg -hide_banner -filters | grep -E " subtitles "`. Homebrew's standard `ffmpeg` and some others ship without it (and without `drawtext`).
  - If it's there: `-vf "subtitles=captions.srt:force_style='FontName=Figtree,FontSize=14,Outline=2,MarginV=60'"`.
  - If it's missing, don't install anything without asking. Either render each caption as a transparent PNG (HTML and CSS screenshotted at the video's size, for example headless Chrome with `--default-background-color=00000000`, using the brand fonts and colours from gs-design's `brand.md` for Gradespace work) and lay them on with `overlay` and `enable='between(t,<start>,<end>)'`, or, when burned-in text isn't needed, add a switchable track with `-i captions.srt -map 0 -map 1 -c copy -c:s mov_text`. On request, install a full build: Windows' `Gyan.FFmpeg` has it; on macOS use the `homebrew-ffmpeg/ffmpeg` tap.
- **Music under speech:** lower the music when someone talks with `sidechaincompress`, for example `[1:a]volume=0.3[m];[m][0:a]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=400[duck];[0:a][duck]amix=inputs=2:duration=first[a]`. Only use music the user owns or has rights to, or licensed stock with its credit kept (see Stock footage and music).
- **Fix loudness:** social and web, `-af loudnorm=I=-14:TP=-1.5:LRA=11`; podcasts, `I=-16`.
- **Fade in and out:** `-vf "fade=t=in:st=0:d=0.5,fade=t=out:st=<end-0.5>:d=0.5" -af "afade=t=in:d=0.5,afade=t=out:st=<end-0.5>:d=0.5"`.
- **Speed:** `-vf "setpts=PTS/1.5" -af "atempo=1.5"` (chain `atempo` for more than 2x).
- **Still frame or poster:** `ffmpeg -ss 3 -i in.mp4 -frames:v 1 poster.png`.
- **GIF:** generate a palette with `palettegen`, then apply it with `paletteuse`, at 12 to 15 fps and 480 to 720 px wide.
- **Smaller file:** raise `-crf` to 23 to 26, or scale down. Keep `+faststart` for the web.

## Graphics over footage

Make each graphic as its own short clip with a transparent background, the same size and frame rate as the video, then lay it over the footage. Keep graphics inside the platform's safe zones (section 2) and use the brand's fonts and colours (gs-design's `brand.md` for Gradespace work).

**HyperFrames.** `npx hyperframes init <name>` makes a project. Write the graphic in its `index.html`, with `background: transparent` on `html` and `body`, the composition's `data-width`, `data-height` and `data-duration` set to match, then:

```
npx hyperframes lint
npx hyperframes render --format webm --quality draft --output lower-third.webm
```

`--format webm` keeps the transparency (`--format mov` does too, as ProRes, for editors). Use `--quality delivery` for the final render.

**Remotion.** In a project with `remotion`, `@remotion/cli`, `react` and `react-dom` installed (all Remotion packages on the same version), give the composition props for everything that changes, then render one file per row of data:

```
npx remotion render src/index.tsx LowerThird out/ade.mov --codec=prores --prores-profile=4444 \
  --pixel-format=yuva444p10le --image-format=png --props='{"name":"Ade","line":"Head barber"}'
```

ProRes 4444 renders fast and makes large files; delete them after assembly. For a small transparent file use `--codec=vp9 --pixel-format=yuva420p --image-format=png` with a `.webm` name, which takes several times longer. Loop over the data in the shell, or use `--props=file.json` per version. Don't set a background colour on the composition.

**Lay it over the footage.** A transparent WebM must be read with the `libvpx-vp9` decoder, named before its `-i`. Without it FFmpeg drops the transparency and the graphic covers the picture with black:

```
ffmpeg -i cut.mp4 -c:v libvpx-vp9 -i lower-third.webm -filter_complex \
  "[1:v]setpts=PTS+3.5/TB[g];[0:v][g]overlay=0:0:eof_action=pass:enable='gte(t,3.5)'[v]" \
  -map "[v]" -map "0:a?" <encode> out.mp4
```

`setpts=PTS+3.5/TB` starts the graphic 3.5 seconds in. A ProRes `.mov` needs no decoder flag. Chain one `overlay` per graphic. Full-screen scenes (an intro, an end card) are rendered as ordinary MP4s and joined to the footage like any other clip.

Animated word-by-word captions are a graphic too: transcribe, then build them in HyperFrames from the timed words (its skills cover captions) and overlay the result. Always offer the `.srt` as well.

Without Node, make titles as transparent PNGs (HTML rendered with gs-design's `scripts/render.py --transparent`) and overlay them with `enable='between(t,<start>,<end>)'`. Avoid `drawtext`, which many builds lack.

## Stock footage and music

When the user's footage has gaps, or there is none, read `photos.md` beside this file and use `scripts/stock.py`: `search "<what is in the shot>" --type video` for footage (needs the user's own free Pixabay or Pexels key), `--type audio` for music and sounds (Openverse, no key), and no `--type` for photos, which become footage with a slow push-in (`zoompan`, or a HyperFrames scene). Look at a frame of every clip and listen to the start of every track before using it.

Conform each stock clip to the timeline's size and frame rate before cutting. Keep `CREDITS.md` with the project. A track or clip whose licence requires credit is named in the end card or the last seconds on screen, and every credit goes in the description text you hand over (`stock.py credits --format line`).

## Rough cut for your editor

When the user will finish in Premiere Pro, DaVinci Resolve or Final Cut Pro, hand over a timeline they can keep editing, not just a flat video. Every clip stays trimmable, and the originals stay untouched.

1. Decide the cut: the moments, their order, the b-roll over jump cuts, any music. Write it as a cut list, `cut.json`, in the Studio set folder. The cut list format is at the top of `scripts/timeline.py`. In brief: `fps`, `width`, `height`, and `tracks`, each holding clips with `file`, `in`, `out` and `start`. The first video track is V1, the story; a second video track is V2, for overlays; audio tracks hold music. Use the original files where they are, so the editor links to full-quality media.
2. Cut the same list with FFmpeg into `preview.mp4` (720p is fine), so the user can watch it in Studio first.
3. Write the timeline files: `python3 <this skill>/scripts/timeline.py cut.json -o <set>/a`. This writes `a.fcpxml`, `a.xml` and `a.edl`. It needs only Python 3. It reads the sources with ffprobe, checks for overlaps and for out points past the end of a file, and writes absolute file paths. Sources should share the timeline's frame rate (23.976, 25, 29.97 or 30, for example). Conform any that don't with FFmpeg first.
4. Put each cut in Studio as one variant, with its preview as `file` and the timeline files beside it:

   ```json
   {
     "id": "A",
     "title": "Open on the laugh",
     "note": "0:58, 14 clips, b-roll on V2",
     "file": "a.mp4",
     "timeline": { "fcpxml": "a.fcpxml", "xml": "a.xml", "edl": "a.edl" }
   }
   ```

   Studio then shows Open in DaVinci Resolve, Premiere Pro and Final Cut Pro buttons under the video.

Tell the user how to open each file:

- **Premiere Pro:** File → Import, then choose the `.xml`. The sequence appears in the Project panel.
- **DaVinci Resolve:** File → Import → Timeline, then choose the `.fcpxml`. Leave the media where it is so Resolve finds it. The free version works.
- **Final Cut Pro:** File → Import → XML, then choose the `.fcpxml`.
- **Anything else:** the `.edl` holds V1 only, with no overlays or music.

If the user moves the media, the editor asks to relink; point it at the new folder. Offer captions as an `.srt` beside the timeline, so the user can style them in their editor.

## 5. Check before showing

For every output:

1. `ffprobe` it: the duration, size, frame rate and audio match what you meant.
2. Extract frames at the start, the middle, the end and around every cut, caption and graphic (`-ss <t> -frames:v 1`), and look at them. Check framing, cropped faces, caption and graphic placement against the platform's safe zones, spelling and black frames. A graphic that shows as a black frame lost its transparency: see Graphics over footage.
3. Check the sound: `ffmpeg -i out.mp4 -af ebur128 -f null -` for loudness, and `silencedetect` for unexpected gaps.
4. Fix what you find, then check again.

If you couldn't check something, such as how it sounds, say so.

## 6. Deliver

List the options with one line each, say which you recommend and why, and give the file paths. After the user picks, render the final file at full quality in each size they need, and name files `<project>-<platform>-<length>s.mp4`. Re-render the graphics at each size instead of scaling them, so text stays sharp and inside the safe zones.

With the video, hand over: a poster frame for the thumbnail, the captions as `.srt`, a short description for the post with the credits line in it, `CREDITS.md` if any stock was used, and the HyperFrames or Remotion project folder so the graphics can be changed later.

## Run record

When the work is finished, follow `run-record.md` beside this file.
