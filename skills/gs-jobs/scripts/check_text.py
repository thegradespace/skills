#!/usr/bin/env python3
"""Count words exactly and flag text that reads as unnatural, for gs-jobs documents.

Usage:
  check_text.py FILE [--limit N] [--chars N] [--sections]

--limit N   word limit for the whole file (or for each section with --sections)
--chars N   character limit instead, for form boxes that count characters
--sections  check each "## " section separately (behaviour statements)

Counts ignore <!-- evidence --> markers and markdown symbols, as a form would.
Prints JSON: one result per section, each with words, chars, limit, over and flags.
"""
import json
import re
import sys

AI_TELLS = [
    "delve", "leverage", "leveraging", "utilise", "utilize", "synergy", "synergies",
    "passionate about", "i am excited to", "i am thrilled", "thrilled to", "eager to",
    "in today's fast-paced", "fast-paced environment", "dynamic environment",
    "it's not just", "not only", "furthermore", "moreover", "additionally",
    "a testament to", "spearheaded", "seamlessly", "robust", "cutting-edge",
    "game-changer", "navigate the complexities", "ever-evolving", "plethora",
    "i believe i would be a great fit", "proven track record", "results-driven",
    "team player", "hard-working", "go-getter", "think outside the box",
    "wealth of experience", "honed", "tapestry", "embark", "unwavering",
]
WEAK = ["responsible for", "duties included", "helped to", "was involved in"]


def plain(text: str) -> str:
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"^#{1,6}\s+.*$", " ", text, flags=re.M)  # headings aren't submitted
    text = re.sub(r"[*_`>#|]", " ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9£$€%][A-Za-z0-9£$€%'’.,/-]*", text))


def flags_for(text: str, behaviour: bool) -> list:
    lower = text.lower()
    found = []
    for phrase in AI_TELLS:
        if re.search(r"\b" + re.escape(phrase) + r"\b", lower):
            found.append(f"AI-sounding phrase: \"{phrase}\"")
    for phrase in WEAK:
        if phrase in lower:
            found.append(f"weak phrasing: \"{phrase}\" (say what you did)")
    if text.count("—") > 2:
        found.append(f"{text.count('—')} em dashes; use full stops or commas")
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    for s in sentences:
        if words(s) > 40:
            found.append(f"long sentence ({words(s)} words): \"{s[:60]}…\"")
    openers = {}
    for s in sentences:
        first = s.split()[0].lower() if s.split() else ""
        openers[first] = openers.get(first, 0) + 1
    for first, n in openers.items():
        if n >= 4 and first not in ("i",):
            found.append(f"{n} sentences start with \"{first}\"")
    i_starts = openers.get("i", 0)
    if sentences and i_starts / len(sentences) > 0.6 and len(sentences) >= 5:
        found.append(f"{i_starts} of {len(sentences)} sentences start with \"I\"; vary them")
    if behaviour and re.search(r"\bwe\b", lower):
        found.append("\"we\" in a behaviour statement; panels score what you did, so use \"I\"")
    if "[needs" in lower:
        found.append("unfilled [NEEDS] marker")
    return found


def check(name: str, raw: str, limit, chars, behaviour: bool) -> dict:
    text = plain(raw)
    count_words, count_chars = words(text), len(text)
    over = (chars is not None and count_chars > chars) or (limit is not None and count_words > limit)
    return {
        "section": name,
        "words": count_words,
        "chars": count_chars,
        "limit": chars if chars is not None else limit,
        "unit": "characters" if chars is not None else "words",
        "over": over,
        "flags": flags_for(text, behaviour),
    }


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    path, limit, chars, sections = argv[0], None, None, "--sections" in argv
    if "--limit" in argv:
        limit = int(argv[argv.index("--limit") + 1])
    if "--chars" in argv:
        chars = int(argv[argv.index("--chars") + 1])
    raw = open(path, encoding="utf-8").read()
    behaviour = sections or "behaviour" in path.lower()
    if sections:
        parts = re.split(r"^##\s+(.*)$", raw, flags=re.M)
        results = [check(parts[i].strip(), parts[i + 1], limit, chars, behaviour)
                   for i in range(1, len(parts) - 1, 2)]
    else:
        results = [check(path.rsplit("/", 1)[-1], raw, limit, chars, behaviour)]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 1 if any(r["over"] or r["flags"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
