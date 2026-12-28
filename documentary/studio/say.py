"""Turn a script line into exact sounds: names from names.json, numbers as people say them, the rest from the voice's dictionary."""
import re

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
STAND_IN = "Dobbin"


def two(n):
    return ONES[n] if n < 20 else TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")


def number(match):
    n = int(match.group())
    if n < 100:
        return two(n)
    if 2000 <= n < 2010:
        return "two thousand" + (" and " + ONES[n - 2000] if n > 2000 else "")
    if n >= 2100 or 1000 <= n < 1100:
        raise SystemExit(f"Write this number out in words: {n}")
    hundreds, rest = divmod(n, 100)
    return two(hundreds) + (" hundred" if rest == 0 else " oh " + ONES[rest] if rest < 10 else " " + two(rest))


def spoken(line):
    """1923 becomes nineteen twenty-three, and 163 Mill Lane becomes one sixty-three Mill Lane."""
    if re.search(r"\d,\d", line):
        raise SystemExit(f"Write this number out in words: {line}")
    line = re.sub(rf"({MONTHS}), (\d{{4}})", r"\1 \2", line)
    return re.sub(r"\d+", number, line)


def sounds(tokenizer, line, names, lang="en-us"):
    """Swap each name for a plain word so the sentence keeps its rhythm, then swap the exact sounds back in."""
    line, held = spoken(line.replace("’", "'")), []
    lookup = {w: v["sounds"] for k, v in names.items() for w in k.split("|")}

    def hold(match):
        s = lookup[match[1]]
        if match[2]:
            s += "ɪz" if s[-1] in "szʃʒʧʤ" else "s" if s[-1] in "ptkfθ" else "z"
        held.append(s)
        return STAND_IN

    if lookup:
        words = "|".join(map(re.escape, sorted(lookup, key=len, reverse=True)))
        line = re.sub(rf"(?<!\w)({words})((?:'s)?)(?!\w)", hold, line)
    out = tokenizer.phonemize(line, lang)
    if held:
        stand = tokenizer.phonemize(STAND_IN, lang).strip().lstrip("ˈˌ")
        parts = re.split(r"[ˈˌ]?" + re.escape(stand).replace("ɑː", "ˈ?ɑː"), out)
        if len(parts) != len(held) + 1:
            raise SystemExit(f"A name was lost in this line. Try rewording it: {line}")
        out = parts[0] + "".join(h + p for h, p in zip(held, parts[1:]))
    unknown = sorted({c for c in out if c not in tokenizer.vocab})
    if unknown:
        raise SystemExit(f"The voice has no sound for {unknown} in: {line}")
    return out
