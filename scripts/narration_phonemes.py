#!/usr/bin/env python3
"""Hebrew-roots words as phonemes, for recorded narration.

A neural voice reads English beautifully and Hebrew transliteration badly:
left to itself it turns "Ya'aqoḇ" into noise and "Yahuah" into whatever the
spelling suggests. So no Hebrew word is left to the voice's guesswork. Every
one is handed over as an exact string of phonemes, built from the SAME
lexicon the on-device reader uses (assets/pronunciation.js, which follows
the pronunciation column of CLAUDE.md):

    Yahuah      yah-oo-wah        ->  jɑuwˈɑ
    Dawiḏ       dah-weed          ->  dɑwˈid
    shamayim    shah-mah-yeem     ->  ʃɑmˈɑjim
    Ruach       roo-akh           ->  ɹˈuɑx

A word the lexicon does not hold but which carries a Hebrew mark (ḇ ḏ ḥ ḵ ĕ
or an ayin) is read straight from its transliteration by the same sound
values. Everything else is ordinary English and is left to the voice.

The phoneme alphabet is the one Kokoro was trained on (misaki's): A = the
vowel of "day", I = "eye", O = "go", ɑ = "father", ɛ = "bed", i = "see",
u = "food", x = the guttural kh of "Bach"; ˈ and ˌ mark the stressed
syllable and stand directly before its vowel.

Stress follows Hebrew: the last syllable unless the word is one of the
well-known penultimate shapes — the dual -ayim (sha-MA-yim), -yahu
(Ali-YA-hu), a furtive final a (RU-akh, Ma-SHI-akh), or a segolate
(ME-lek, NE-phesh). STRESS below overrides the rule for any single word.

    python3 scripts/narration_phonemes.py Yahuah Dawiḏ "Ya'aqoḇ's"   # show
    python3 scripts/narration_phonemes.py --check                    # whole canon
"""
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_text as S  # noqa: E402  (LEXICON, pron_key — one source of truth)

LEXICON = S.LEXICON
LEAVE_ALONE = {"the", "and", "all", "call", "hall", "shall", "small", "tall",
               "wall", "fall", "ball"}

# The guttural. "x" is the true sound (Bach, loch) and is in the voice's
# alphabet; set to "k" or "h" if a voice cannot say it cleanly.
KH = "x"

# Words whose stress the rules below would get wrong: lexicon key -> index
# of the stressed syllable (0 = first; negative counts from the end).
STRESS = {
    "qodesh": 0, "qodash": -1, "ohel": 0, "boqer": 0, "torah": -1,
    "pesach": 0, "noah": 0, "noach": 0, "selah": 0, "sheol": -1,
    "amen": -1, "sinai": -1, "shabbath": -1, "mosheh": -1, "yahudah": -1,
    "yahuah": -1, "yahusha": -2, "aluah": -2, "kepha": 0, "ester": -1,
    "eden": 0, "lewi": -1, "halleluyah": -1, "abba": 0, "rabbi": 0,
    "satan": -1, "miryam": -1, "yoseph": -1, "kena'an": -1, "kenaan": -1,
}

# Lexicon entries that are English words wearing a Hebrew mark ("Baḇylon").
# The voice already says these well; it is handed the plain spelling.
ENGLISH = re.compile(r"(^|-)(ih|uh|uhn)(-|$)")
ENGLISH_KEYS = {"immerser", "immersers", "babylon", "babylonian", "babylonians",
                "damascus", "euphrates", "hebrew", "hebrews", "philistine",
                "philistines"}
# Lexicon names that are also small English words. Written with a capital
# (or a mark) it is the name — Ḥam, Dan, Gaḏ, Be'er; in plain lower case it
# is the English word and the voice keeps it.
LOWER_ENGLISH = {"ham", "dan", "gad", "en", "er", "beer", "abed", "arab",
                 "tidal", "al", "lod", "yah", "adar", "og", "seba"}

# A name in its Hebrew form that happens to carry no mark and is not in the
# lexicon — Uriyah, Remalyahu, Balaq, Tsippor, Yahther. English spelling
# never looks like this, so these too are read by their letters.
HEBREW_SHAPE = re.compile(
    r"^(Yah[a-z]{3,}|[A-Z][a-z]*yahu|[A-Z][a-z]{2,}yah|[A-Z][a-z]*q(?!u)[a-z]*|"
    r"Ts[a-z]+|[A-Z][a-z]*(kh|sh|ts)[a-z]*al)(ites?)?$")

AYIN = "‘’‚‛ʻʼʹ׳'`´"
AYIN_RE = re.compile("[" + AYIN + "]")
WORD_RE = re.compile("[A-Za-zÀ-ɏḀ-ỿ" + AYIN + "]+")
POSSESSIVE = re.compile("^(.*?)(?:[’']s|(?<=s)[’'])$")

# ---------------------------------------------------------------- respelling
ONSET = {
    "kh": KH, "sh": "ʃ", "th": "θ", "ts": "ts", "ch": "tʃ", "gh": "ɡ",
    "ph": "f", "zh": "ʒ", "y": "j", "r": "ɹ", "g": "ɡ", "c": "k", "q": "k",
    "j": "ʤ", "x": "ks",
}
SYL = re.compile(r"^([^aeiou]*?)([aeiou]+|y)(h(?![aeiou])|y(?![aeiou]))?"
                 r"([^aeiou]*?)(e?)(s?)$")


def _cons(s):
    """Respelling consonants -> phonemes ("khs" -> "xs", "shm" -> "ʃm")."""
    out, i = "", 0
    while i < len(s):
        if s[i:i + 2] in ONSET:
            out += ONSET[s[i:i + 2]] if s[i:i + 2] != "kh" else KH
            i += 2
        else:
            out += ONSET.get(s[i], s[i])
            i += 1
    return out


def _vowel(v, tail, coda, magic):
    """One respelling nucleus -> phoneme. `tail` is a following h or y
    ("ah", "ay"); `magic` is a silent e after the coda ("ite", "ale")."""
    if magic and coda:
        if v == "a":
            return "ɛ" if coda == "r" else "A"      # yah-zare, yah-ee-ale
        if v in ("i", "y"):
            return "I"                              # leh-wite, rye
        if v == "o":
            return "O"                              # ah-hah-rone
        if v == "u":
            return "u"
    if v == "y":
        return "I"                                  # "rye" without its e
    if coda.startswith("r"):                        # beh-air, nah-khohr
        if v == "ai":
            return "ɛ"
        if v == "o":
            return "ɔ"
    if tail == "y":
        return {"a": "A", "e": "A", "o": "Y", "u": "i"}.get(v, "i")
    if tail == "h":
        return {"a": "ɑ", "e": "ɛ", "i": "ɪ", "o": "O", "u": "ʌ", "oo": "u",
                "ee": "i"}.get(v, "ɑ")
    return {"a": "ɑ", "e": "ɛ", "i": "ɪ", "o": "ɔ", "u": "ʌ", "ee": "i",
            "oo": "u", "ai": "I", "ay": "A", "ie": "I", "ei": "A",
            "oa": "O", "ou": "u", "ea": "i", "ia": "iɑ", "ua": "uɑ"}.get(v, "ɑ")


def syllables_of(respelling):
    """'shah-mah-yeem' -> [(onset, vowel, coda, source), ...] in phonemes."""
    out = []
    for raw in respelling.lower().replace(" ", "-").split("-"):
        if not raw:
            continue
        m = SYL.match(raw)
        if not m:
            raise ValueError(f"cannot read syllable {raw!r} in {respelling!r}")
        on, v, tail, coda, magic, plural = m.groups()
        if not on and v == "y":                     # a bare "y" never occurs
            raise ValueError(raw)
        vowel = _vowel(v, tail, coda, magic)
        if magic and not coda:                      # "rye": y + silent e
            vowel = "I" if v == "y" else vowel
        out.append((_cons(on), vowel, _cons(coda) + ("s" if plural else ""), raw))
    return out


# ------------------------------------------------------------ transliteration
MARKS = {"ḇ": "v", "ḏ": "d", "ḥ": "X", "ḵ": "X", "ḡ": "g", "ṭ": "t", "ṣ": "S",
         "ĕ": "e", "ē": "e", "ā": "a", "ă": "a", "â": "a", "ī": "i", "î": "i",
         "ō": "o", "ô": "o", "ū": "u", "û": "u", "é": "e", "è": "e"}
DIGRAPH = {"sh": "ʃ", "ts": "S", "tz": "S", "th": "θ", "ph": "f", "kh": "X",
           "ch": "X", "ck": "k"}
VOWELS = "aeiou"


def translit_syllables(word):
    """A marked Hebrew word not in the lexicon, read by its letters:
    'Tsiḏqiyahu' -> tsid-ki-ya-hu. Returns the same shape as syllables_of."""
    w = unicodedata.normalize("NFC", word).lower()
    w = "".join(MARKS.get(c, c) for c in w)
    w = unicodedata.normalize("NFD", w)
    w = "".join(c for c in w if not unicodedata.combining(c))
    w = AYIN_RE.sub("'", w)
    english = ""
    m = re.search(r"(itess|ites?|ians?)$", w)       # an English ending
    if m and len(w) - len(m.group(1)) >= 3:
        english, w = m.group(1), w[:-len(m.group(1))]
    # letters -> one symbol per sound; "'" marks a syllable break
    units, i = [], 0
    while i < len(w):
        two = w[i:i + 2]
        c = w[i]
        if two in DIGRAPH:
            units.append(DIGRAPH[two]); i += 2; continue
        if c == "q" or c == "c":
            units.append("k")
        elif c == "y":
            prev_v = units and units[-1] in VOWELS
            next_v = i + 1 < len(w) and w[i + 1] in VOWELS
            if next_v or not prev_v:
                units.append("j")                    # consonant y
            else:
                units.append("Y")                    # glide closing a vowel
        elif c == "h" and units and units[-1] in VOWELS and \
                (i == len(w) - 1 or w[i + 1] not in VOWELS + "'y"):
            pass                # h closing a syllable is silent: Yah-ther, -ah
        elif c == "j":
            units.append("ʤ")
        elif c == "x":
            units += ["k", "s"]
        elif c.isalpha() or c == "'" or c in "XSʃθ":
            units.append(c)
        i += 1
    # doubled consonants are one sound
    slim = []
    for u in units:
        if slim and u == slim[-1] and u not in VOWELS and u != "'":
            continue
        slim.append(u)
    units = slim
    # nuclei
    VOW = {"a": "ɑ", "e": "ɛ", "i": "i", "o": "O", "u": "u"}
    GLIDE = {"a": "I", "e": "A", "o": "Y", "u": "ui", "i": "i"}
    parts = []                                       # ("C", x) | ("V", x) | ("|",)
    i = 0
    while i < len(units):
        u = units[i]
        if u == "'":
            parts.append(("|", ""))
        elif u in VOWELS:
            nxt = units[i + 1] if i + 1 < len(units) else ""
            if nxt == "Y":
                parts.append(("V", GLIDE[u])); i += 1
            elif u + nxt in ("ai", "ei"):
                parts.append(("V", "I" if u == "a" else "A")); i += 1
            else:
                parts.append(("V", VOW[u]))
        elif u == "Y":
            parts.append(("V", "i"))
        else:
            parts.append(("C", {"X": KH, "S": "ts", "r": "ɹ", "g": "ɡ"}.get(u, u)))
        i += 1
    # syllabify: consonants between two vowels split so one opens the next
    syls, onset, cur = [], "", None
    pending = []
    for kind, val in parts + [("END", "")]:
        if kind == "C":
            pending.append(val)
        elif kind == "|":
            pending.append("|")
        else:
            if cur is None:
                onset = "".join(p for p in pending if p != "|")
            else:
                if kind == "END":
                    coda, nxt_on = [p for p in pending if p != "|"], []
                elif "|" in pending:
                    k = pending.index("|")
                    coda, nxt_on = pending[:k], [p for p in pending[k:] if p != "|"]
                elif len(pending) <= 1:
                    coda, nxt_on = [], pending
                else:
                    coda, nxt_on = pending[:-1], pending[-1:]
                syls.append((onset, cur, "".join(coda), ""))
                onset = "".join(nxt_on)
            cur = val if kind == "V" else None
            pending = []
    if not syls:
        return None
    if english:
        end = {"ite": "It", "ites": "Its", "itess": "Itəs", "ian": "iən",
               "ians": "iənz"}[english]
        on = syls[-1][2][-1:] if syls[-1][2] else ""
        if on:
            o, v, c, r = syls[-1]
            syls[-1] = (o, v, c[:-1], r)
        syls.append((on, end[0], end[1:], "+" + english))
    return syls


# -------------------------------------------------------------------- stress
def stress_index(syls, key=""):
    """Which syllable carries the stress (see the module docstring)."""
    n = len(syls)
    if key in STRESS:
        return STRESS[key] % n
    if n == 1:
        return 0
    # An English ending never takes the stress: Yasharal-ite, Lewit-ical.
    tail = syls[-1][3]
    if tail.startswith("+") or tail in ("ite", "ites", "ish", "ic", "nik", "kal"):
        return stress_index(syls[:-1], "")
    last, prev = syls[-1], syls[-2]
    if n >= 3 and last[0] == "h" and last[1] == "u" and not last[2] and \
            prev[0] == "j" and prev[1] == "ɑ":
        return n - 2                                 # -yahu
    if last[0] == "j" and last[1] == "i" and last[2] == "m" and \
            prev[1] == "ɑ" and not prev[2] and n >= 3:
        return n - 2                                 # -ayim
    if not last[0] and last[1] == "ɑ" and last[2] in ("", KH) and \
            not prev[2] and prev[1] in ("u", "i", "O", "ɛ", "A"):
        return n - 2                                 # furtive: ru-akh, No-akh
    if last[1] == "ɛ" and last[2] and prev[1] == "ɛ" and not prev[2]:
        return n - 2                                 # segolate: me-lek
    if last[1] == "ɑ" and last[2] == KH and prev[1] == "ɛ" and not prev[2]:
        return n - 2                                 # ze-rach, pe-sach
    return n - 1


def assemble(syls, key=""):
    at = stress_index(syls, key)
    out = ""
    for i, (on, v, coda, _raw) in enumerate(syls):
        mark = "ˈ" if i == at else ("ˌ" if i == 0 and at >= 3 else "")
        # Two like vowels meeting across an ayin (Ya-aqoḇ, Ba-al) are two
        # beats, not one long vowel: the second is lightly struck.
        if not mark and not on and i and not syls[i - 1][2] and \
                syls[i - 1][1][-1:] == v[:1]:
            mark = "ˌ"
        out += on + mark + v + coda
    # the same consonant closing one syllable and opening the next is said once
    return re.sub(r"([^ˈˌɑɛiuOAIYɪɔʌə])\1", r"\1", out)


# --------------------------------------------------------------- one word
def _lexicon_respelling(key):
    """Mirror of wordFor() in pronunciation.js (minus the possessive, which
    the narrator hands to the voice as an ordinary English 's)."""
    if key in LEXICON:
        return LEXICON[key], key
    if len(key) > 4 and key.startswith("ha") and key[2:] in LEXICON:
        return "hah " + LEXICON[key[2:]], key[2:]
    for suf, say in (("im", "eem"), ("oth", "ohth"), ("ot", "oht"), ("s", "s")):
        if len(key) > len(suf) + 2 and key.endswith(suf) and key[:-len(suf)] in LEXICON:
            base = LEXICON[key[:-len(suf)]]
            return (base + "s" if suf == "s" else base + "-" + say), ""
    return None, ""


def phonemes_for(word):
    """(phonemes, how) for one written word, or (None, how) to leave it to
    the voice. `how` is 'lexicon', 'letters', 'english' or 'plain'."""
    key = S.pron_key(word)
    if key in LEAVE_ALONE:
        return None, "plain"
    if key in LOWER_ENGLISH and word == key:
        return None, "plain"
    resp, stem = _lexicon_respelling(key)
    if resp and key.endswith("itess"):
        resp = None                                  # read by its letters
    if resp:
        if ENGLISH.search(resp) or key in ENGLISH_KEYS:
            return None, "english"
        if " " in resp:                               # "hah mah-shee-akh"
            head, rest = resp.split(" ", 1)
            return (assemble(syllables_of(head)).replace("ˈ", "") + " " +
                    assemble(syllables_of(rest), stem)), "lexicon"
        return assemble(syllables_of(resp), stem or key), "lexicon"
    if S.is_hebrewish(word) or HEBREW_SHAPE.match(word):
        syls = translit_syllables(word)
        if syls:
            return assemble(syls, key), "letters"
    return None, "plain"


def plain_spelling(word):
    """'Baḇylon' -> 'Babylon', for the words the voice says by itself."""
    w = unicodedata.normalize("NFC", word)
    for a, b in (("ḇ", "b"), ("Ḇ", "B"), ("ḏ", "d"), ("ḥ", "h"), ("ḵ", "k"),
                 ("ḡ", "g"), ("ĕ", "e"), ("Ĕ", "E"), ("Ḥ", "H")):
        w = w.replace(a, b)
    w = unicodedata.normalize("NFD", w)
    return "".join(c for c in w if not unicodedata.combining(c))


def mark_up(text):
    """Plain verse text -> the same text with every Hebrew word written as
    misaki's inline pronunciation: [Yahuah](/jɑuwˈɑ/). A possessive stays
    outside the brackets so the voice adds its own 's."""
    def one(m):
        tok = m.group(0)
        lead = re.match("^[" + AYIN + "]*", tok).group(0)
        body = tok[len(lead):]
        trail = ""
        pm = POSSESSIVE.match(body)
        if pm and pm.group(1):
            trail, body = "'s" if not body.endswith(("’", "'")) else "'", pm.group(1)
        else:
            t2 = re.search("[" + AYIN + "]+$", body)
            if t2:
                body = body[:t2.start()]
        if not body:
            return ""
        ph, how = phonemes_for(body)
        if how == "english":
            return plain_spelling(body) + trail
        if ph is None:
            # an English word: keep its own apostrophes (don't, man's)
            return AYIN_RE.sub("'", body) + trail
        return "".join(f"[{body.replace('[', '').replace(']', '')}](/{p}/)" if j == 0
                       else f" [{body}](/{p}/)"
                       for j, p in enumerate([ph])) + trail
    return WORD_RE.sub(one, text)


# ------------------------------------------------------------------- report
def _check():
    import glob
    import json
    from collections import Counter
    how_n, types, bad = Counter(), {}, []
    for f in sorted(glob.glob(str(Path(__file__).resolve().parent.parent /
                                  "assets/text/*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        for ch in d["chapters"].values():
            for v in ch["verses"]:
                t = re.sub(r"<[^>]+>", " ", v["t"])
                for tok in WORD_RE.findall(t):
                    body = tok.strip(AYIN)
                    pm = POSSESSIVE.match(body)
                    if pm and pm.group(1):
                        body = pm.group(1)
                    try:
                        ph, how = phonemes_for(body)
                    except Exception as e:           # noqa: BLE001
                        bad.append((body, str(e)))
                        continue
                    how_n[how] += 1
                    if ph:
                        types.setdefault(how, Counter())[(body, ph)] += 1
    print("words:", dict(how_n))
    for how, c in types.items():
        print(f"\n{how}: {len(c)} distinct")
        for (w, ph), n in c.most_common(60 if how == "lexicon" else 40):
            print(f"  {n:6d}  {w:22s} {ph}")
    if bad:
        print("\nUNREADABLE:", bad[:20])
        return 1
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(_check())
    for w in sys.argv[1:]:
        print(f"{w:24s} {phonemes_for(w)}   {mark_up(w)}")
