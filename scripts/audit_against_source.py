#!/usr/bin/env python3
"""
audit_against_source.py

Word for word: is what the reader shows what the source prints?

find_missing_text.py asks one question of the PDF (is every run of ten
words somewhere in the canon?) and is blind in the other direction. This
audit lines the two up instead. For each book it

  1. re-reads the book's own pages from its source PDF and puts that raw
     text through the same deliberate changes the canon has been through
     (transliterate.py, then the words.js tables via sweep_text.repair),
  2. finds each verse of assets/text/<book>.json on those pages and lines
     the two up word by word (a verse that crosses a column or a page is
     found in its pieces), and
  3. explains every place the two differ, or reports it — and then asks
     the opposite question of the page: which of its words did no verse
     claim?

A difference is explained when it is one of the things done on purpose:

  spacing     the same letters, differently spaced or hyphenated
              ("moun tains" / "mountains", "set-apart" / "set apart")
  respelling  one word for one word with the same consonants — the name
              unification (Yirmeyahu / Yahrmeyahu, Shemu'ĕl / Shamu'Al)
  numbers     verse, chapter and page numbers the page prints inline
  the Name    "(YAHUAH)" set beside every HWHY
  gloss       the bracketed English beside a Hebrew word
  moved       PDF words that are in the canon, only elsewhere (the next
              book's opening on a shared page, a two-column page read
              across) — and canon words that are on the page, elsewhere
  apparatus   running heads, folios and the editions' own notes

Whatever is left is printed with its context: words on the page that the
reader does not show, words in the reader that the page does not print,
and words that differ. Those are the places to read by eye.

Usage:
    python3 scripts/audit_against_source.py              # every book
    python3 scripts/audit_against_source.py luke iyob    # some books
    python3 scripts/audit_against_source.py --pairs      # tally the differing words
    python3 scripts/audit_against_source.py --min 3      # hide runs shorter than 3 words
    python3 scripts/audit_against_source.py --columns    # the column-aware reading of each page
    python3 scripts/audit_against_source.py --orphans    # list page text no verse claims
"""
import json
import os
import re
import difflib
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transliterate as T  # noqa: E402
import sweep_text as S     # noqa: E402
import unify_names as U    # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT_DIR = ROOT / "assets" / "text"
INDEX_PATH = ROOT / "assets" / "index.json"
PDF_DIR = ROOT / "SCRIPTURE"
CACHE = Path(os.environ.get("BESORAH_PDF_CACHE", tempfile.gettempdir())) / "besorah-pdf-pages"

TAG = re.compile(r"<[^>]+>")
FN = re.compile(r'<span class="fn">.*?</span>', re.S)
GLUED = re.compile(r"(?<=\d)(?=[A-Za-zÀ-ɏḀ-ỿ])|"
                   r"(?<=[A-Za-zÀ-ɏḀ-ỿ])(?=\d)")
NGRAM = 4


def fold(word):
    s = unicodedata.normalize("NFD", word.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def skeleton(w):
    """What two spellings of one name share: the consonants."""
    s = w.replace("j", "y").replace("ph", "f").replace("ck", "k")
    s = s.replace("q", "k").replace("c", "k").replace("v", "b").replace("w", "b")
    s = re.sub(r"[aeiouhy]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


LETTERS = "A-Za-zÀ-ɏḀ-ỿ"
TOKEN = re.compile("[" + LETTERS + "]+(?:['’‛ʼ‘][" + LETTERS + "]+)*|\\d+")


def tokens(text):
    """[(folded, original)] for every word and number in a run of text."""
    out = []
    for m in TOKEN.finditer(TAG.sub(" ", text)):
        f = fold(m.group(0))
        if f:
            out.append((f, m.group(0)))
    return out


READING = "pypdf"


def pdf_pages(name):
    """Every page of a PDF as text. Two readings are available, because
    they fail differently: pypdf follows the order the page was typeset in
    (which interleaves the columns of a two-column page), and "columns" is
    the column-aware reading the extractor itself uses. A difference that
    shows up against both is a difference in the words, not in the order
    they were read."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / (re.sub(r"[^A-Za-z0-9]+", "_", name) + "." + READING + ".json")
    src = PDF_DIR / name
    if cached.exists() and cached.stat().st_mtime >= src.stat().st_mtime:
        return json.loads(cached.read_text(encoding="utf-8"))
    if READING == "columns":
        import extract_text as E
        n = len(E.get_pdf(name).pages)
        pages = [E.extract_page_text(name, i + 1) or "" for i in range(n)]
    else:
        from pypdf import PdfReader
        pages = [(p.extract_text() or "") for p in PdfReader(str(src)).pages]
    cached.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    return pages


_rules = None
_names = None


def as_the_reader_sees(raw):
    """Raw PDF English -> the vocabulary of the canon."""
    global _rules, _names
    if _rules is None:
        _rules = T.build_replacements(T.DIVINE, T.PEOPLE_PATRIARCHS, T.PEOPLE_LEADERS,
                                      T.PEOPLE_J_NAMES, T.PEOPLE_TRIBES, T.PLACES, T.TERMS)
        _names = U.build_map(U.count_words())
    s = T.transliterate(raw, _rules)
    s = T.repair_stranded_yisra(s)
    s = T.yi_ye_to_yah(s)
    s = T.el_suffix_to_al(s)
    s = "\n".join(S.repair(line) for line in s.split("\n"))
    s = U.apply(s, _names, "")
    return T.annotate_hwhy(s)


def verses_of(data):
    """(reference, text) for every verse and intro, footnotes left out."""
    for cn in sorted(data["chapters"], key=int):
        ch = data["chapters"][cn]
        if ch.get("intro"):
            yield f"{cn}:intro", FN.sub(" ", ch["intro"])
        for v in ch["verses"]:
            yield f"{cn}:{v['n']}", FN.sub(" ", v["t"])


def spans(info, index):
    """(pdf, first page, last page) for a book. Some books record a page for
    every chapter and some only the page the book opens on, so the last
    page is taken from where the next book in the same PDF begins."""
    by_pdf = {}
    for ch in info["chapters"].values():
        by_pdf.setdefault(ch["pdf"], []).append(ch["page"])
    out = []
    for name, pp in by_pdf.items():
        first, last = min(pp), max(pp)
        later = [min(c["page"] for c in o["chapters"].values() if c["pdf"] == name)
                 for o in index["books"]
                 if o is not info and o.get("chapters")
                 and any(c["pdf"] == name for c in o["chapters"].values())]
        later = [x for x in later if x > first]
        nxt = min(later) if later else None
        if nxt is not None:
            last = max(last, nxt - 1)
        elif len(set(pp)) == 1:
            last = 10 ** 6                      # the last book of its PDF
        out.append((name, first, last))
    return out


HEAD = re.compile(r"^(?:\d+\s*){0,2}(?:(?:st|nd|rd|th)\s+)?(?:[^\W\d][\w'’‛]*\s*){1,3}(?:\d+\s*){0,2}$", re.U)
HOUSE_ONLY = set("qadash qodash qadashiyms haqodashim witness".split())
GLOSS_WORDS = set("set apart place ones one most faithful sheol assemblies assembly "
                  "yahuah babylon babylonian babylonians".split())
APPARATUS = re.compile(
    r"Chapter\s+[IVXLC0-9]+|CHAP[.,]|Page\s*\||Lumpkin|The Apocrypha|Including Books|"
    r"Ethiopic Bible|Author'?s\s+[Nn]ote|\b[A-ZḆḎḤḴḠĔ]{3,}\b", re.U)
K = 3


def shingles(seq, n=4):
    return {tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)}


class Page:
    """The words of a book's pages, and where each run of K of them sits."""

    def __init__(self, toks):
        self.toks = toks
        self.f = [t[0] for t in toks]
        self.claimed = [False] * len(toks)
        self.where = {}
        for i in range(len(self.f) - K + 1):
            self.where.setdefault(tuple(self.f[i:i + K]), []).append(i)

    def find(self, seq):
        """Where `seq` stands word for word on these pages, or None."""
        n = len(seq)
        if n >= K:
            for pos in self.where.get(tuple(seq[:K]), ()):
                if self.f[pos:pos + n] == seq:
                    return pos
            return None
        if not hasattr(self, "short"):
            self.short = {}
            for i, w in enumerate(self.f):
                self.short.setdefault(w, []).append(i)
        for pos in self.short.get(seq[0], ()) if seq else ():
            if self.f[pos:pos + n] == seq:
                return pos
        return None

    def locate(self, v, near):
        """The offset at which most of v's K-grams agree; ties go to `near`."""
        votes = Counter()
        for i in range(len(v) - K + 1):
            for pos in self.where.get(tuple(v[i:i + K]), ()):
                votes[(pos - i) // 6] += 1
        if not votes:
            return None
        best = max(votes.values())
        cands = [b for b, n in votes.items() if n >= max(1, best - 1)]
        b = min(cands, key=lambda b: (abs(b * 6 - near) > 4000, -votes[b], abs(b * 6 - near)))
        return b * 6


def align(page, v, near, before=(), after=(), depth=0):
    """Line a verse's words up with the page. Returns (diffs, last position).
    A diff is (kind, page from, page to, verse from, verse to). `before` and
    `after` are the neighbouring verses' nearest words: a verse that runs
    over a column or a page continues beside them, not beside the words the
    page happens to print next."""
    off = page.locate(v, near) if len(v) >= K else None
    if off is None:
        return [("lost", None, None, 0, len(v))], near
    lo = max(0, off - 10)
    hi = min(len(page.f), off + len(v) + 40)
    sm = difflib.SequenceMatcher(None, page.f[lo:hi], v, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if not blocks:
        return [("lost", None, None, 0, len(v))], near
    # Agreement comes in chains: runs of matching words with only a word or
    # two between them. Where the page jumps (a column ends, a running head
    # intervenes) the chain breaks, and the rest of the verse is elsewhere.
    chains, cur = [], [blocks[0]]
    for prev, b in zip(blocks, blocks[1:]):
        gap_a = b.a - (prev.a + prev.size)
        gap_b = b.b - (prev.b + prev.size)
        # a lone agreeing word only continues a chain it is right beside
        reach = 6 if min(prev.size, b.size) >= 2 else 2
        if gap_a <= reach and gap_b <= reach:
            cur.append(b)
        else:
            chains.append(cur)
            cur = [b]
    chains.append(cur)
    core = max(chains, key=lambda c: sum(b.size for b in c))
    if sum(b.size for b in core) < min(K, len(v)):
        return [("lost", None, None, 0, len(v))], near
    a_first, b_first = core[0].a, core[0].b
    a_last, b_last = core[-1].a + core[-1].size, core[-1].b + core[-1].size
    out = []
    for prev, b in zip(core, core[1:]):
        out.append(("diff", lo + prev.a + prev.size, lo + b.a, prev.b + prev.size, b.b))
    for i in range(lo + a_first, lo + a_last):
        page.claimed[i] = True
    end = lo + a_last

    def claim(pos, n):
        for i in range(pos, pos + n):
            page.claimed[i] = True

    for is_head, h1, h2 in ((True, 0, b_first), (False, b_last, len(v))):
        piece = v[h1:h2]
        if not piece:
            continue
        # the same words, beside the chain, on the page?
        a1, a2 = (lo + a_first - len(piece), lo + a_first) if is_head else (end, end + len(piece))
        a1, a2 = max(0, a1), min(len(page.f), a2)
        beside = page.f[a1:a2]
        if explain(beside, piece):
            claim(a1, a2 - a1)
            out.append(("diff", a1, a2, h1, h2))
            continue
        # a long piece is a verse in its own right: find it elsewhere
        if len(piece) >= 8 and depth < 4:
            sub, e2 = align(page, piece, a1,
                            before if is_head else (), () if is_head else after, depth + 1)
            for kind, x1, x2, y1, y2 in sub:
                out.append((kind, x1, x2, y1 + h1, y2 + h1))
            continue
        # a short piece: it continues beside its neighbour's words
        ctx = (list(before) + piece) if is_head else (piece + list(after))
        pos = page.find(ctx) if len(ctx) > len(piece) else None
        if pos is not None:
            claim(pos, len(ctx))
            continue
        bare = [w for w in piece if w not in GLOSS_WORDS and not w.isdigit()]
        if not bare:
            continue
        if len(bare) >= 3:
            pos = page.find(piece)
            if pos is None:
                pos = page.find(bare)
            if pos is not None:
                claim(pos, len(bare))
                continue
        out.append(("edge", a1, a2, h1, h2))
    return out, end


def explain(pa, jb):
    """Why two runs of words differ, if it is one of the things done on purpose."""
    pa_w = [w for w in pa if not w.isdigit()]
    jb_w = [w for w in jb if not w.isdigit()]
    if not pa_w and not jb_w:
        if [w for w in jb if w.isdigit()] and not pa:
            return None
        return "numbers"
    if "".join(pa_w) == "".join(jb_w):
        return "numbers" if pa_w == jb_w else "spacing"
    if len(pa_w) == len(jb_w) and all(skeleton(x) == skeleton(y) for x, y in zip(pa_w, jb_w)):
        return "respelling"
    if not pa_w and set(jb_w) <= GLOSS_WORDS:
        return "gloss / the Name"
    return None


def audit(bid, info, index, canon_known, min_run, pairs):
    data = json.loads((TEXT_DIR / f"{bid}.json").read_text(encoding="utf-8"))
    toks = []
    for pdf_name, first, last in spans(info, index):
        pages = pdf_pages(pdf_name)
        lo, hi = max(1, first), min(len(pages), last + 2)
        raw = "\n".join(pages[p - 1] for p in range(lo, hi + 1))
        toks += tokens(as_the_reader_sees(raw))
    page = Page(toks)
    findings, stats = [], Counter()
    near = 0
    verses = [(ref, tokens(text)) for ref, text in verses_of(data)]
    verses = [(ref, vt) for ref, vt in verses if vt]
    for vi, (ref, vt) in enumerate(verses):
        v = [t[0] for t in vt]
        before = [t[0] for t in verses[vi - 1][1][-3:]] if vi else []
        after = [t[0] for t in verses[vi + 1][1][:3]] if vi + 1 < len(verses) else []
        diffs, near2 = align(page, v, near, before, after)
        if near2 is not None:
            near = near2
        for kind, a1, a2, b1, b2 in diffs:
            if kind == "lost":
                read = " ".join(t[1] for t in vt[b1:b2])
                if all(w in GLOSS_WORDS or w.isdigit() for w in v[b1:b2]):
                    continue
                stats["not on the page"] += 1
                findings.append((ref, "reader only", "", read))
                continue
            pa, jb = page.f[a1:a2], v[b1:b2]
            if kind == "edge" and pa == jb:
                continue
            why = explain(pa, jb)
            if why is None and kind == "edge":
                # a word or two at the verse's edge, set against the words
                # the page has beside it: the same once the gloss is set aside?
                bare = [w for w in jb if w not in GLOSS_WORDS]
                beside = page.f[a2 - len(bare):a2] if b1 == 0 else page.f[a1:a1 + len(bare)]
                if bare == beside or not bare:
                    why = "gloss / the Name"
                elif len(bare) == len(beside) and all(
                        skeleton(x) == skeleton(y) for x, y in zip(beside, bare)):
                    why = "respelling"
            if why:
                stats[why] += 1
                if why == "respelling":
                    for x, y in zip([w for w in pa if not w.isdigit()],
                                    [w for w in jb if not w.isdigit()]):
                        if x != y:
                            pairs[("respelled", x, y)] += 1
                continue
            pg = " ".join(t[1] for t in page.toks[a1:a2]) if pa else ""
            rd = " ".join(t[1] for t in vt[b1:b2])
            pa_w = [w for w in pa if not w.isdigit()]
            jb_w = [w for w in jb if not w.isdigit()]
            if pa_w and not jb_w and len(pa_w) <= 3 and HEAD.match(pg) and re.search(r"\d", pg):
                stats["running heads / moved"] += 1
                continue
            if jb_w and not pa_w and set(jb_w) <= HOUSE_ONLY:
                stats["gloss / the Name"] += 1
                continue
            if pa_w and not jb_w and (APPARATUS.search(pg) or
                                      all(tuple(pa[i:i + 4]) in canon_known
                                          for i in range(max(1, len(pa) - 3)))):
                stats["running heads / moved"] += 1
                continue
            kindname = "differs" if pa_w and jb_w else ("page only" if pa_w else "reader only")
            pairs[(kindname, " ".join(pa_w), " ".join(jb_w))] += 1
            if max(len(pa_w), len(jb_w)) < min_run:
                stats["short"] += 1
                continue
            findings.append((ref, kindname, pg, rd))
    # the opposite question: page words no verse claimed
    run = []
    orphans = []
    for i, tok in enumerate(page.toks + [("", "")]):
        if i < len(page.toks) and not page.claimed[i]:
            run.append(i)
            continue
        if run:
            words = [page.f[j] for j in run if not page.f[j].isdigit()]
            text = " ".join(page.toks[j][1] for j in run)
            seq = [page.f[j] for j in run]
            in_canon = sum(1 for k in range(len(seq) - 3) if tuple(seq[k:k + 4]) in canon_known)
            if len(words) >= max(4, min_run) and in_canon < max(1, (len(seq) - 3) * 0.5) \
                    and not (APPARATUS.search(text) and len(words) < 12):
                orphans.append(text)
            run = []
    return findings, orphans, stats


def main():
    argv = sys.argv[1:]
    min_run = 1
    if "--min" in argv:
        i = argv.index("--min")
        min_run = int(argv[i + 1]); del argv[i:i + 2]
    global READING
    if "--columns" in argv:
        READING = "columns"
    show_pairs = "--pairs" in argv
    show_orphans = "--orphans" in argv
    wanted = [a for a in argv if not a.startswith("--")]

    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    canon_known = set()
    for path in sorted(TEXT_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        seq = []
        for _, text in verses_of(data):
            seq += [t[0] for t in tokens(text)]
        canon_known |= shingles(seq)

    pairs = Counter()
    total = Counter()
    count = orphan_count = 0
    for b in index["books"]:
        if wanted and b["id"] not in wanted:
            continue
        if not b.get("chapters") or not (TEXT_DIR / f"{b['id']}.json").exists():
            continue
        found, orphans, stats = audit(b["id"], b, index, canon_known, min_run, pairs)
        total.update(stats)
        if found or (orphans and show_orphans):
            print(f"\n=== {b['id']} ({b['english']}) — {len(found)} place(s)"
                  + (f", {len(orphans)} unclaimed run(s) on the page" if orphans else ""))
        for ref, kind, pg, rd in found:
            count += 1
            print(f"  {ref:9} [{kind}]  page: {pg[:300]!r}  reader: {rd[:300]!r}")
        if show_orphans:
            for text in orphans:
                orphan_count += 1
                print(f"  [on the page, in no verse] {text[:500]}")
        else:
            orphan_count += len(orphans)
    print("\nExplained differences:")
    for k, n in total.most_common():
        print(f"  {k:24} {n}")
    print(f"\n{count} place(s) where a verse and its page differ; "
          f"{orphan_count} run(s) on the page that no verse claims"
          + ("" if show_orphans else " (--orphans lists them)") + ".")
    if show_pairs:
        print("\nDiffering words (kind, page, reader, times):")
        for (kind, x, y), n in sorted(pairs.items(), key=lambda kv: (kv[0][0], -kv[1])):
            print(f"  {kind:12} {x!r:40} {y!r:40} {n}")


if __name__ == "__main__":
    main()
