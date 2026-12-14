# Stock photos, footage and music, with credits

Use real photographs when the piece is about real things: people, places, food, products, events. A photograph does the work that shapes and gradients can't. Never pass off a stock or generated image as the client's own shop, staff, customers or results.

## Find, look, download

`scripts/stock.py` beside this file searches free sources and keeps the record of who to credit. It needs only Python 3.

```
python3 <this skill>/scripts/stock.py search "barber cutting hair" --orientation portrait --dir assets/stock
python3 <this skill>/scripts/stock.py get wikimedia:116285949 --dir assets/stock --width 2400
python3 <this skill>/scripts/stock.py credits --dir assets/stock --format line
```

1. **Search for the picture, not the topic.** Describe what is in the frame ("hands kneading dough on a floured table"), and run two or three different searches. `--orientation` is `landscape`, `portrait` or `square`. `--type video` finds footage and `--type audio` finds music.
2. **Look before you choose.** Open the `preview` of each candidate and view it. Judge it on: one clear subject, room for the words where the layout needs them, light and colour that suit the brand, and nothing that dates it or looks staged. Reject watermarks, visible logos and anything under about 2000 px on its long side for print or full-screen use.
3. **Download with `get`.** It saves the file in `--dir`, adds it to `credits.json` there and rewrites `CREDITS.md`. Keep that folder with the project.

Openverse and Wikimedia Commons work with no account, so there is always something to search. Pixabay, Pexels and Unsplash usually have the better commercial photographs, and each needs the user's own free API key in `PIXABAY_API_KEY`, `PEXELS_API_KEY` or `UNSPLASH_ACCESS_KEY`, set in the environment or saved as `NAME=value` lines in `~/.config/gradespace/stock.env`. Never print a key or put one in a project file. Pixabay photos download at up to 1280 px, which suits slides and social graphics but not print; its video is full size. Keep searches few and deliberate: these services are for a person's requests, not bulk collection.

If the free sources don't have a good enough picture, say so and tell the user that a free Pixabay key (pixabay.com/api/docs, shown after sign-in) adds more photos and stock video, or ask them to supply photos. Never use a weak photo to avoid asking.

A photo the user supplies, or one from a paid library, goes in the same folder. Add a line for it to `CREDITS.md` by hand with where it came from.

## Credit every time

- **`credit_required: true`** (Creative Commons BY licences): the credit line must appear on the piece or directly beside it, with the creator and the licence. On a flyer or graphic, set it small along an edge (about 5 pt in print, 18 px on a 1080 px graphic) where it stays readable. On a slide, put it on the slide. In a video, put it in the end card and the description.
- **Not required** (Pexels, Unsplash, Pixabay, CC0, public domain): still keep the record. Credit on the piece when there is room, and always in the handover: `stock.py credits --format line` gives a sentence for a caption, a credits slide or a video description, and `--format html` gives it with links for a web page.
- **Hand over `CREDITS.md`** with the finished files, and say in your reply which photos were used and which need their credit kept visible.
- Changing a photo (cropping, colour, cutting out) is allowed by every licence the script lists. Share-alike photos are left out by default, because the finished design would have to carry the same licence.

## What a licence does not cover

- **People.** A recognisable person has not agreed to advertise anything. Don't use one in a way that suggests they endorse the business, are its customer or staff, or have a health, money or legal problem. Prefer hands, backs, crowds and details.
- **Brands and artwork.** Logos, products with visible branding, artworks and some buildings need their owner's permission.
- **News and places.** Don't use a photo of a real event or place as if it were another.

If a picture carries any of these risks, choose another or tell the user plainly.

## Generated images

Use an image model only when one is available in this session and the user wants it or no photograph exists. Never generate a real person, a real product or a place the audience could mistake for the real one. Record it in `CREDITS.md` as generated, with the tool, and say so in the handover.
