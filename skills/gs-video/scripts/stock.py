#!/usr/bin/env python3
"""Find and download stock photos, video and music, and keep a record of who to credit.

Usage:
  python3 stock.py search "barber cutting hair" --orientation portrait
  python3 stock.py get openverse:1a2b3c --dir assets/stock --width 2400
  python3 stock.py credits --dir assets/stock --format line

  search   lists matches as JSON: a key, size, creator, licence, a preview URL and the page.
           Look at the previews before choosing; a title is not enough to judge a photo.
  get      downloads the chosen keys into --dir and adds each to credits.json there.
           It also rewrites CREDITS.md, the acknowledgment to hand over with the work.
  credits  prints the acknowledgment again: md, text, line (one sentence) or html.

Sources. Two need no account, three need a free API key of your own:
  openverse   no key     photos and audio under Creative Commons licences
  wikimedia   no key     Wikimedia Commons photos; CC BY, CC0 and public domain
  pixabay     PIXABAY_API_KEY       photos (up to 1280 px) and video, credit not required
  pexels      PEXELS_API_KEY        photos and video, credit not required
  unsplash    UNSPLASH_ACCESS_KEY   photos, credit not required
A key can also live in ~/.config/gradespace/stock.env, one NAME=value per line.

--provider auto (the default) uses every source that works on this machine. --type is
photo (default), video (pexels, pixabay) or audio (openverse).

Only files that may be used commercially and changed are listed. Share-alike licences
(CC BY-SA) are left out unless you pass --share-alike, because a design that uses one must
be shared under the same licence. "credit_required": true means the credit line must
appear on the piece or beside it; for the others a credit is a courtesy we still keep.

A licence covers the photographer's copyright only. It does not clear a recognisable
person, a private building, a logo or an artwork shown in the picture.

Needs only Python 3.8+. Nothing is installed.
"""

import argparse
import datetime
import html
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "gradespace-skills-stock/1.0 (+https://thegradespace.com)"
KEYS = {"pexels": "PEXELS_API_KEY", "unsplash": "UNSPLASH_ACCESS_KEY", "pixabay": "PIXABAY_API_KEY"}
KINDS = {
    "openverse": ("photo", "audio"),
    "wikimedia": ("photo",),
    "pexels": ("photo", "video"),
    "unsplash": ("photo",),
    "pixabay": ("photo", "video"),
}
ORDER = ("pexels", "unsplash", "pixabay", "openverse", "wikimedia")
EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "video/mp4": ".mp4",
       "audio/mpeg": ".mp3", "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/x-wav": ".wav",
       "audio/flac": ".flac"}


def load_keys():
    """Keys saved in ~/.config/gradespace/stock.env (NAME=value per line) count when the environment has none."""
    path = os.path.join(os.path.expanduser("~"), ".config", "gradespace", "stock.env")
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                name, _, value = line.strip().partition("=")
                if name in KEYS.values() and value and not os.environ.get(name):
                    os.environ[name] = value.strip().strip("\"'")
    except OSError:
        pass


def fail(message):
    sys.exit("stock.py: " + message)


def tls():
    """A context that can verify certificates even where Python ships without a CA list
    (the python.org installer on macOS does until its "Install Certificates" step is run)."""
    context = ssl.create_default_context()
    if context.cert_store_stats().get("x509_ca"):
        return context
    bundles = ["/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"]
    try:
        import certifi
        bundles.insert(0, certifi.where())
    except ImportError:
        pass
    for bundle in bundles:
        if os.path.exists(bundle):
            context.load_verify_locations(bundle)
            break
    return context


def fetch(url, headers=None, raw=False, timeout=60):
    request = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=tls()) as response:
            body = response.read()
            if raw:
                return body, response.headers.get_content_type()
            return json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise RuntimeError("HTTP %s from %s" % (error.code, urllib.parse.urlsplit(url).netloc))
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise RuntimeError("%s (%s)" % (error, urllib.parse.urlsplit(url).netloc))


def query_string(params):
    return urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})


def strip_tags(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


# Each source returns the same record: enough to choose, download and credit a file.
def record(provider, ident, kind, **fields):
    base = {"key": "%s:%s" % (provider, ident), "provider": provider, "type": kind, "title": "",
            "creator": "", "creator_url": "", "page": "", "preview": "", "download": "",
            "width": 0, "height": 0, "duration": 0, "licence": "", "licence_url": "",
            "credit_required": False, "share_alike": False}
    base.update({k: v for k, v in fields.items() if v is not None})
    return base


def search_openverse(args):
    kind = "audio" if args.type == "audio" else "images"
    aspect = {"landscape": "wide", "portrait": "tall", "square": "square"}.get(args.orientation)
    params = {"q": args.query, "page_size": args.count, "license_type": "commercial,modification",
              "mature": "false"}
    if kind == "images":
        params.update({"aspect_ratio": aspect, "category": "photograph"})
    data = fetch("https://api.openverse.org/v1/%s/?%s" % (kind, query_string(params)))
    out = []
    for item in data.get("results", []):
        licence = (item.get("license") or "").lower()
        marks = licence in ("cc0", "pdm")
        name = "CC0" if licence == "cc0" else "Public domain" if licence == "pdm" else \
            ("CC %s %s" % (licence.upper(), item.get("license_version") or "")).strip()
        out.append(record(
            "openverse", item["id"], args.type, title=item.get("title") or "",
            creator=item.get("creator") or "", creator_url=item.get("creator_url") or "",
            page=item.get("foreign_landing_url") or "", preview=item.get("thumbnail") or item.get("url"),
            download=item.get("url"), width=item.get("width") or 0, height=item.get("height") or 0,
            duration=round((item.get("duration") or 0) / 1000, 1), licence=name,
            licence_url=item.get("license_url") or "", credit_required=not marks,
            share_alike="sa" in licence.split("-")))
    return out


def search_wikimedia(args):
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
              "gsrsearch": "filetype:bitmap " + args.query, "gsrlimit": min(args.count * 3, 50),
              "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": args.width}
    data = fetch("https://commons.wikimedia.org/w/api.php?" + query_string(params))
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = []
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        meta = {k: (v or {}).get("value", "") for k, v in (info.get("extmetadata") or {}).items()}
        short = meta.get("LicenseShortName", "")
        code = short.lower()
        free = code.startswith(("cc0", "public domain", "pd")) or code.startswith("cc by")
        if not free or "nc" in code.split("-") or "nd" in code.split("-") or info.get("mime") not in EXT:
            continue
        wide, high = info.get("width") or 0, info.get("height") or 0
        shape = "landscape" if wide > high * 1.1 else "portrait" if high > wide * 1.1 else "square"
        if args.orientation and shape != args.orientation:
            continue
        out.append(record(
            "wikimedia", page["pageid"], "photo",
            title=re.sub(r"^File:|\.\w+$", "", page.get("title", "")),
            creator=strip_tags(meta.get("Artist", ""))[:120], page=info.get("descriptionurl", ""),
            preview="https://commons.wikimedia.org/wiki/Special:FilePath/%s?width=640"
            % urllib.parse.quote(page.get("title", "")[5:].replace(" ", "_")),
            download=info.get("thumburl") or info.get("url"),
            width=wide, height=high, licence=short, licence_url=meta.get("LicenseUrl", ""),
            credit_required=meta.get("AttributionRequired", "true").lower() != "false",
            share_alike="sa" in code.replace(" ", "-").split("-")))
    return out[:args.count]


def search_pexels(args):
    head = {"Authorization": os.environ[KEYS["pexels"]]}
    params = query_string({"query": args.query, "per_page": args.count, "orientation": args.orientation})
    licence = {"licence": "Pexels licence", "licence_url": "https://www.pexels.com/license/"}
    if args.type == "video":
        data = fetch("https://api.pexels.com/videos/search?" + params, head)
        out = []
        for item in data.get("videos", []):
            files = [f for f in item.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
            if not files:
                continue
            # The smallest file that still covers the asked width, else the largest there is.
            enough = [f for f in files if max(f["width"], f.get("height") or 0) >= args.width]
            best = min(enough, key=lambda f: f["width"]) if enough else max(files, key=lambda f: f["width"])
            out.append(record(
                "pexels", "v%s" % item["id"], "video", creator=(item.get("user") or {}).get("name", ""),
                creator_url=(item.get("user") or {}).get("url", ""), page=item.get("url", ""),
                preview=item.get("image", ""), download=best["link"], width=best["width"],
                height=best.get("height") or 0, duration=item.get("duration") or 0, **licence))
        return out
    data = fetch("https://api.pexels.com/v1/search?" + params, head)
    return [record(
        "pexels", item["id"], "photo", title=item.get("alt") or "", creator=item.get("photographer", ""),
        creator_url=item.get("photographer_url", ""), page=item.get("url", ""),
        preview=item["src"].get("medium", ""), width=item.get("width") or 0, height=item.get("height") or 0,
        download=item["src"]["original"] + "?auto=compress&cs=tinysrgb&w=%d" % args.width, **licence)
        for item in data.get("photos", [])]


def search_unsplash(args):
    head = {"Authorization": "Client-ID " + os.environ[KEYS["unsplash"]], "Accept-Version": "v1"}
    shape = {"square": "squarish"}.get(args.orientation, args.orientation)
    params = query_string({"query": args.query, "per_page": args.count, "orientation": shape,
                           "content_filter": "high"})
    data = fetch("https://api.unsplash.com/search/photos?" + params, head)
    return [record(
        "unsplash", item["id"], "photo", title=item.get("alt_description") or item.get("description") or "",
        creator=(item.get("user") or {}).get("name", ""),
        creator_url=((item.get("user") or {}).get("links") or {}).get("html", ""),
        page=(item.get("links") or {}).get("html", ""), preview=item["urls"].get("small", ""),
        download=item["urls"]["raw"] + "&w=%d&q=85&fm=jpg" % args.width,
        ping=(item.get("links") or {}).get("download_location", ""),
        width=item.get("width") or 0, height=item.get("height") or 0, licence="Unsplash licence",
        licence_url="https://unsplash.com/license") for item in data.get("results", [])]


def pixabay_hits(args, kind):
    shape = {"landscape": "horizontal", "portrait": "vertical"}.get(args.orientation)
    base = {"key": os.environ[KEYS["pixabay"]], "q": args.query, "per_page": max(3, args.count),
            "safesearch": "true"}
    if kind == "video":
        return fetch("https://pixabay.com/api/videos/?" + query_string(base)).get("hits", [])
    return fetch("https://pixabay.com/api/?" + query_string(
        {**base, "image_type": "photo", "orientation": shape})).get("hits", [])


def search_pixabay(args):
    licence = {"licence": "Pixabay content licence",
               "licence_url": "https://pixabay.com/service/license-summary/"}
    hits = pixabay_hits(args, args.type)
    if args.type == "video":
        out = []
        for item in hits[:args.count]:
            sizes = [v for v in (item.get("videos") or {}).values() if v.get("url")]
            if not sizes:
                continue
            enough = [v for v in sizes if max(v.get("width") or 0, v.get("height") or 0) >= args.width]
            best = min(enough, key=lambda v: v["width"]) if enough else max(sizes, key=lambda v: v.get("width") or 0)
            out.append(record(
                "pixabay", "v%s" % item["id"], "video", title=item.get("tags", ""), creator=item.get("user", ""),
                creator_url="https://pixabay.com/users/%s-%s/" % (item.get("user", ""), item.get("user_id", "")),
                page=item.get("pageURL", ""), preview=best.get("thumbnail", ""), download=best["url"],
                width=best.get("width") or 0, height=best.get("height") or 0,
                duration=item.get("duration") or 0, **licence))
        return out

    def served(item, side):
        # A standard key downloads photos at up to 1280 px on the long side, whatever the original size.
        wide, high = item.get("imageWidth") or 0, item.get("imageHeight") or 0
        ratio = min(1, 1280 / max(wide, high, 1))
        return round((wide if side == "w" else high) * ratio)

    return [record(
        "pixabay", item["id"], "photo", title=item.get("tags", ""), creator=item.get("user", ""),
        creator_url="https://pixabay.com/users/%s-%s/" % (item.get("user", ""), item.get("user_id", "")),
        page=item.get("pageURL", ""), preview=item.get("webformatURL", ""),
        download=item.get("largeImageURL", ""), width=served(item, "w"), height=served(item, "h"),
        **licence) for item in hits[:args.count]]


SEARCH = {"openverse": search_openverse, "wikimedia": search_wikimedia, "pexels": search_pexels,
          "unsplash": search_unsplash, "pixabay": search_pixabay}


def usable(provider, kind):
    return kind in KINDS[provider] and bool(provider not in KEYS or os.environ.get(KEYS[provider]))


def credit_line(item):
    """The words to print for one file, in the form its licence asks for."""
    site = {"pexels": "Pexels", "unsplash": "Unsplash", "pixabay": "Pixabay",
            "wikimedia": "Wikimedia Commons", "openverse": ""}[item["provider"]]
    who = item.get("creator") or "Unknown creator"
    noun = {"photo": "Photo", "video": "Video", "audio": "Music"}[item["type"]]
    if item["provider"] in ("pexels", "unsplash", "pixabay"):
        return "%s by %s on %s" % (noun, who, site)
    title = item.get("title") or "Untitled"
    title = title if len(title) <= 80 else title[:77].rsplit(" ", 1)[0] + "…"
    line = "“%s” by %s, %s" % (title, who, item.get("licence") or "licence unknown")
    return line + (", via %s" % site if site else "")


def cache_path(folder):
    return os.path.join(folder, ".stock-search.json")


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def cmd_search(args):
    if args.provider == "auto":
        providers = [p for p in ORDER if usable(p, args.type)]
    else:
        providers = [p.strip() for p in args.provider.split(",")]
        for provider in providers:
            if provider not in SEARCH:
                fail("unknown source '%s'. Choose from: %s." % (provider, ", ".join(ORDER)))
            if args.type not in KINDS[provider]:
                fail("%s has no %s. Sources with %s: %s." % (
                    provider, args.type, args.type, ", ".join(p for p in ORDER if args.type in KINDS[p])))
            if not usable(provider, args.type):
                fail("%s needs a free API key in %s." % (provider, KEYS[provider]))
    if not providers:
        fail("no source for %s works without a key. Set one of: %s." % (
            args.type, ", ".join(KEYS[p] for p in ORDER if p in KEYS and args.type in KINDS[p])))
    results, notes = [], []
    for provider in providers:
        try:
            found = SEARCH[provider](args)
        except RuntimeError as error:
            notes.append("%s: %s" % (provider, error))
            continue
        kept = [r for r in found if r["download"] and (args.share_alike or not r["share_alike"])]
        if len(kept) < len(found):
            notes.append("%s: left out %d share-alike result(s); pass --share-alike to see them"
                         % (provider, len(found) - len(kept)))
        results += kept
    for item in results:
        item["credit"] = credit_line(item)
        item["query"] = args.query
    cache = read_json(cache_path(args.dir), {})
    cache.update({item["key"]: item for item in results})
    write_json(cache_path(args.dir), cache)
    skipped = [p for p in ORDER if args.type in KINDS[p] and not usable(p, args.type)]
    if args.provider == "auto" and skipped:
        notes.append("not searched (no key): " + ", ".join("%s (%s)" % (p, KEYS[p]) for p in skipped))
    shown = [{k: v for k, v in item.items() if k not in ("download", "ping", "query") and v not in ("", 0)}
             for item in results]
    print(json.dumps({"results": shown, "notes": notes}, indent=2, ensure_ascii=False))
    if not results:
        sys.exit(1)


def kind_of(data):
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    if data[4:8] == b"ftyp":
        return "video/mp4"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if data[:4] == b"OggS":
        return "audio/ogg"
    if data[:4] == b"fLaC":
        return "audio/flac"
    return ""


def slug(text, fallback):
    words = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return "-".join(words.split("-")[:5]) or fallback


def write_credits(folder, ledger):
    lines = ["# Credits", "", "Stock used in this work, and how each may be used.", ""]
    for item in ledger:
        link = item.get("page") or ""
        lines.append("- `%s`: %s%s. %s%s" % (
            item["file"], item["credit"], " (%s)" % link if link else "",
            item.get("licence") or "", ". Credit required" if item.get("credit_required") else ""))
    with open(os.path.join(folder, "CREDITS.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def cmd_get(args):
    cache = read_json(cache_path(args.dir), {})
    ledger = read_json(os.path.join(args.dir, "credits.json"), [])
    saved = []
    for key in args.keys:
        item = cache.get(key)
        if not item:
            fail("'%s' is not in the last searches for --dir %s. Run search first." % (key, args.dir))
        url = item["download"]
        if item["provider"] == "pexels" and item["type"] == "photo":
            url = re.sub(r"([?&]w=)\d+", r"\g<1>%d" % args.width, url)
        if item["provider"] == "unsplash":
            url = re.sub(r"([?&]w=)\d+", r"\g<1>%d" % args.width, url)
        try:
            data, _ = fetch(url, raw=True, timeout=300)
            if item.get("ping"):  # Unsplash asks to be told about each download.
                fetch(item["ping"], {"Authorization": "Client-ID " + os.environ.get(KEYS["unsplash"], "")})
        except RuntimeError as error:
            fail("could not download %s: %s" % (key, error))
        mime = kind_of(data)
        if mime not in EXT:
            fail("%s did not return a usable %s file." % (key, item["type"]))
        ident = key.split(":", 1)[1]
        name = "%s-%s-%s%s" % (item["provider"], slug(item.get("title") or item.get("query"), item["type"]),
                               ident[:10], EXT[mime])
        path = os.path.join(args.dir, name)
        os.makedirs(args.dir, exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        entry = {k: item.get(k, "") for k in (
            "key", "provider", "type", "title", "creator", "creator_url", "page", "licence",
            "licence_url", "credit_required", "share_alike", "credit", "query")}
        entry.update({"file": name, "bytes": len(data),
                      "fetched": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        ledger = [old for old in ledger if old.get("key") != key] + [entry]
        saved.append({"file": path, "credit": entry["credit"], "credit_required": entry["credit_required"],
                      "licence": entry["licence"]})
    write_json(os.path.join(args.dir, "credits.json"), ledger)
    write_credits(args.dir, ledger)
    print(json.dumps({"saved": saved, "credits": os.path.join(args.dir, "CREDITS.md")}, indent=2,
                     ensure_ascii=False))


def cmd_credits(args):
    ledger = read_json(os.path.join(args.dir, "credits.json"), [])
    if args.used:
        ledger = [item for item in ledger if item["file"] in args.used]
    if not ledger:
        fail("no credits recorded in %s." % args.dir)
    if args.format == "md":
        write_credits(args.dir, read_json(os.path.join(args.dir, "credits.json"), []))
        print("\n".join("- %s" % item["credit"] for item in ledger))
    elif args.format == "text":
        print("\n".join(item["credit"] for item in ledger))
    elif args.format == "line":
        print("Credits: " + "; ".join(item["credit"] for item in ledger) + ".")
    else:
        parts = []
        for item in ledger:
            text = html.escape(item["credit"])
            parts.append('<a href="%s">%s</a>' % (html.escape(item["page"]), text) if item.get("page") else text)
        print('<p class="credits">Credits: %s.</p>' % "; ".join(parts))


def main():
    parser = argparse.ArgumentParser(description="Stock photos, video and music with a credit record.")
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search")
    find.add_argument("query")
    find.add_argument("--provider", default="auto")
    find.add_argument("--type", choices=("photo", "video", "audio"), default="photo")
    find.add_argument("--orientation", choices=("landscape", "portrait", "square"))
    find.add_argument("--count", type=int, default=8, help="results per source")
    find.add_argument("--width", type=int, default=2400, help="longest side wanted, in pixels")
    find.add_argument("--share-alike", action="store_true")
    find.add_argument("--dir", default="assets/stock")
    find.set_defaults(run=cmd_search)
    get = sub.add_parser("get")
    get.add_argument("keys", nargs="+")
    get.add_argument("--dir", default="assets/stock")
    get.add_argument("--width", type=int, default=2400)
    get.set_defaults(run=cmd_get)
    credits = sub.add_parser("credits")
    credits.add_argument("--dir", default="assets/stock")
    credits.add_argument("--format", choices=("md", "text", "line", "html"), default="md")
    credits.add_argument("--used", nargs="*", help="only these file names")
    credits.set_defaults(run=cmd_credits)
    args = parser.parse_args()
    load_keys()
    args.run(args)


if __name__ == "__main__":
    main()
