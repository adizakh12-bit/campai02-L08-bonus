# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Controlled, reproducible noise for the translation-loop experiment.

uv run noise.py FILE --type char|word --level 0.2 --seed 42

The same seed always gives the same output. Positions are shuffled once per
seed and the first `level` share is used, so a higher level damages the same
places as a lower one, plus more.
"""
import argparse
import random
import re
import sys
from pathlib import Path

# Physical neighbours on a QWERTY keyboard (letters only).
NEIGHBOURS = {
    "q": "wa", "w": "qeas", "e": "wrsd", "r": "etdf", "t": "ryfg",
    "y": "tugh", "u": "yihj", "i": "uojk", "o": "ipkl", "p": "ol",
    "a": "qwsz", "s": "awedxz", "d": "serfcx", "f": "drtgvc",
    "g": "ftyhbv", "h": "gyujnb", "j": "huikmn", "k": "jiolm",
    "l": "kop", "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb",
    "b": "vghn", "n": "bhjm", "m": "njk",
}


def _hebrew_neighbours():
    """The same keys on the Israeli layout, where ; , . are letters too."""
    near = {k: set(v) for k, v in NEIGHBOURS.items()}
    for a, b in (";p", ";l", ";.", ",m", ",k", ",l", ",.", ".l"):
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    letter = dict(zip("ertyuiopasdfghjkl;zxcvbnm,.",
                      "קראטוןםפשדגכעיחלךףזסבהנמצתץ"))
    return {letter[k]: "".join(letter[o] for o in sorted(v) if o in letter)
            for k, v in near.items() if k in letter}


NEIGHBOURS_HE = _hebrew_neighbours()

RANDOM_WORDS = [
    "banana", "spaceship", "violin", "penguin", "umbrella", "volcano",
    "sandwich", "telescope", "cactus", "trampoline", "dolphin", "candle",
    "glacier", "bicycle", "pirate", "waffle", "lantern", "octopus",
    "blanket", "meteor", "accordion", "pumpkin", "igloo", "feather",
    "submarine", "teapot", "dinosaur", "hammock", "kangaroo", "marble",
]

# The same list in Hebrew (geyser for volcano, which is two words).
RANDOM_WORDS_HE = [
    "בננה", "חללית", "כינור", "פינגווין", "מטרייה", "גייזר",
    "כריך", "טלסקופ", "קקטוס", "טרמפולינה", "דולפין", "נר",
    "קרחון", "אופניים", "פיראט", "וופל", "פנס", "תמנון",
    "שמיכה", "מטאור", "אקורדיון", "דלעת", "איגלו", "נוצה",
    "צוללת", "קומקום", "דינוזאור", "ערסל", "קנגורו", "גולה",
]

# A word may contain inner marks: don't, 1,400, 1.8, best-known.
WORD = re.compile(r"\w+(?:[.,'’-]\w+)*")


def is_hebrew(text):
    """True if most letters are Hebrew."""
    letters = [c for c in text if c.isalpha()]
    return sum("א" <= c <= "ת" for c in letters) > len(letters) / 2


def _pick(items, level, rng):
    """Return round(level * n) of the items, in a seed-fixed random order."""
    if not 0 <= level <= 1:
        raise ValueError("level must be between 0 and 1")
    items = list(items)
    rng.shuffle(items)
    return items[:round(level * len(items))]


def _neighbour(char, rng):
    near = NEIGHBOURS.get(char.lower()) or NEIGHBOURS_HE.get(char)
    if near is None:
        raise ValueError(f"no keyboard neighbours defined for {char!r}")
    new = rng.choice(near)
    return new.upper() if char.isupper() else new


def char_noise(text, level, seed):
    """Damage a fraction `level` of the letters: replace, delete or swap."""
    rng = random.Random(seed)
    chosen = _pick((i for i, c in enumerate(text) if c.isalpha()), level, rng)
    chosen_set = set(chosen)
    out = list(text)
    for i in chosen:
        op = rng.choice(("replace", "delete", "swap"))
        substitute = _neighbour(text[i], rng)
        nxt = i + 1
        can_swap = (nxt < len(text) and text[nxt].isalpha()
                    and nxt not in chosen_set and text[nxt] != text[i])
        if op == "delete":
            out[i] = ""
        elif op == "swap" and can_swap:
            out[i], out[nxt] = text[nxt], text[i]
        else:
            out[i] = substitute
    return "".join(out)


def word_noise(text, level, seed):
    """Replace a fraction `level` of the words with unrelated words of its language."""
    rng = random.Random(seed)
    words = RANDOM_WORDS_HE if is_hebrew(text) else RANDOM_WORDS
    chosen = _pick(WORD.finditer(text), level, rng)
    swaps = [(m.start(), m.end(), rng.choice(words)) for m in chosen]
    for start, end, word in sorted(swaps, reverse=True):
        text = text[:start] + word + text[end:]
    return text


def add_noise(text, kind, level, seed):
    """Single entry point: kind is none, char or word."""
    if kind == "none" or level == 0:
        return text
    return {"char": char_noise, "word": word_noise}[kind](text, level, seed)


def main():
    ap = argparse.ArgumentParser(description="Add reproducible noise to a text")
    ap.add_argument("file", type=Path)
    ap.add_argument("--type", choices=("char", "word"), required=True)
    ap.add_argument("--level", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    text = args.file.read_text(encoding="utf-8").strip()
    print(add_noise(text, args.type, args.level, args.seed))


if __name__ == "__main__":
    main()
