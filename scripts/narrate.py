#!/usr/bin/env python3
"""Record the scripture in a natural voice — Kokoro narration, chapter by
chapter, with every Hebrew word pronounced from the lexicon.

    pip install -r scripts/narration-requirements.txt     # once (ffmpeg too)
    python3 scripts/narrate.py bereshith:1-3 tehillim:23  # some chapters
    python3 scripts/narrate.py bereshith                  # a whole book
    python3 scripts/narrate.py --all --shard 3/20         # the canon, in parts
    python3 scripts/narrate.py --all --plan               # how long it would be
    python3 scripts/narrate.py --manifest                 # re-list what is recorded

For each chapter it writes, under  narration/<voice>/<book>/ :

    <chapter>.mp3    the reading (mono, 24 kHz)
    <chapter>.json   {"d": seconds, "v": [[verse, start, end], ...], "h": hash}

and it keeps  narration/manifest.json  — the list the reader page consults.
Where a chapter is listed there the page plays the recording and lights
each verse as it is read; anywhere else it falls back to the device voice.

What is spoken is the verse as a listener should hear it: footnotes, the
paleo letters HWHY and the bracketed English glosses are left out, and
"(YAHUAH) HWHY" is simply "Yahuah". Hebrew words never reach the voice as
spelling — narration_phonemes.py turns each into exact phonemes first.

A chapter already recorded from the same words, voice and speed is skipped,
so the job can be stopped and resumed, or split across machines with
--shard i/n (each shard takes every n-th chapter).

The model files (~340 MB) are fetched once into --models (default
~/.cache/besorah-kokoro) from the kokoro-onnx release page.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import narration_phonemes as NP  # noqa: E402

TEXT_DIR = ROOT / "assets" / "text"
INDEX = ROOT / "assets" / "index.json"
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL, VOICES = "kokoro-v1.0.onnx", "voices-v1.0.bin"
RATE = 24000
VERSION = 1            # bump to re-record everything after a pipeline change

VOICE_NAMES = {
    "af_heart": "Heart (woman, warm)", "af_bella": "Bella (woman, bright)",
    "af_nicole": "Nicole (woman, soft)", "af_sarah": "Sarah (woman)",
    "am_michael": "Michael (man)", "am_fenrir": "Fenrir (man, deep)",
    "am_onyx": "Onyx (man, low)", "am_puck": "Puck (man, light)",
}

GLOSS = re.compile(r"\s*\((?:Assemblies|Assembly|Most Set Apart Place|Set Apart Ones|"
                   r"Set Apart One|Set Apart Place|Set Apart|Faithful|Sheol)\)")
ONES = ("zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def number_words(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    rest = n % 100
    return ONES[n // 100] + " hundred" + (" and " + number_words(rest) if rest else "")


# ------------------------------------------------------------------- text
def drop_spans(html, classes):
    """Remove <span class="x">…</span> for the given classes, nesting and
    all (a footnote may hold a divine-name span of its own)."""
    out, i, skip = [], 0, 0
    stack = []
    for m in re.finditer(r"<span class=\"([a-z]+)\">|</span>", html):
        if not skip:
            out.append(html[i:m.start()])
        i = m.end()
        if m.group(1):
            dropping = m.group(1) in classes
            stack.append(dropping)
            skip += dropping
        elif stack:
            skip -= stack.pop()
    if not skip:
        out.append(html[i:])
    return "".join(out)


def spoken(html):
    """One verse of markup -> the words a narrator reads."""
    s = drop_spans(html, {"fn", "hwhy"})
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\(\s*YAHUAH\s*\)", "Yahuah", s)
    s = GLOSS.sub("", s)
    s = s.replace("YAHUAH", "Yahuah")
    # quotation marks carry no sound; an opening single quote would be
    # taken for an ayin, so the curly singles go unless they sit in a word
    s = re.sub(r"(?<![A-Za-zÀ-ɏḀ-ỿ])[‘’'](?=[A-Za-zÀ-ɏḀ-ỿ])", "", s)
    s = re.sub(r"(?<=[A-Za-zÀ-ɏḀ-ỿ,.;:!?])[’'](?![A-Za-zÀ-ɏḀ-ỿ])", "", s)
    s = s.replace("“", '"').replace("”", '"').replace("‘", "").replace("…", "...")
    s = re.sub(r"\s*[–—−]\s*", " — ", s)
    s = re.sub(r"\[|\]", "", s)
    s = re.sub(r"(?<=\s)[’'‘\"](?=\s|$)", "", s)        # a quote mark left alone
    return re.sub(r"\s+", " ", s).strip()


def segments(book, cn):
    """[(verse number or 0 for the heading/intro, text)] for one chapter."""
    ch = book["chapters"][cn]
    name = book["hebrew"].title().replace("’S", "’s")
    name = re.sub(r"^(\d) ", lambda m: ("First ", "Second ", "Third ", "Fourth ",
                                        "Fifth ")[int(m.group(1)) - 1], name)
    unit = "Psalm" if book["id"].startswith("tehillim") else "chapter"
    head = f"{name}, {unit} {number_words(int(cn))}." if book["chapter_count"] > 1 else f"{name}."
    out = [(0, head)]
    if ch.get("intro"):
        out.append((0, spoken(ch["intro"])))
    for v in ch["verses"]:
        t = spoken(v["t"])
        if t:
            out.append((v["n"], t))
    return out


# ------------------------------------------------------------------ voice
class Narrator:
    def __init__(self, models, voice, speed):
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        from kokoro_onnx import Kokoro
        from misaki import en, espeak
        models = Path(models).expanduser()
        models.mkdir(parents=True, exist_ok=True)
        for f in (MODEL, VOICES):
            if not (models / f).exists():
                print(f"fetching {f} …", flush=True)
                urllib.request.urlretrieve(RELEASE + f, models / f)
        self.k = Kokoro(str(models / MODEL), str(models / VOICES))
        if voice not in self.k.voices.files:
            sys.exit(f"no voice {voice!r}; have: " + " ".join(sorted(self.k.voices.files)))
        self.g2p = en.G2P(trf=False, british=False,
                          fallback=espeak.EspeakFallback(british=False))
        self.voice, self.speed = voice, speed

    def phonemes(self, text):
        ph, _ = self.g2p(NP.mark_up(text))
        return ph.replace("❓", "")

    def say(self, text):
        import numpy as np
        ph = self.phonemes(text)
        if not re.search(r"[^\s.,;:!?\"—…()-]", ph):
            return np.zeros(0, dtype=np.float32)
        audio, _ = self.k.create(ph, voice=self.voice, speed=self.speed,
                                 is_phonemes=True)
        return audio.astype(np.float32)


def encode(pcm, path, fmt, bitrate):
    """float32 mono PCM -> mp3 / m4a / opus through ffmpeg."""
    codec = {"mp3": ["-c:a", "libmp3lame", "-b:a", bitrate],
             "m4a": ["-c:a", "aac", "-b:a", bitrate, "-movflags", "+faststart"],
             "opus": ["-c:a", "libopus", "-b:a", bitrate, "-application", "voip"],
             "wav": ["-c:a", "pcm_s16le"]}[fmt]
    tmp = path.with_suffix(".part." + fmt)
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar",
                        str(RATE), "-ac", "1", "-i", "-", *codec, str(tmp)],
                       input=pcm.tobytes())
    if p.returncode:
        sys.exit("ffmpeg failed")
    tmp.replace(path)


def record(nar, book, cn, out_dir, fmt, bitrate, force=False):
    import numpy as np
    segs = segments(book, cn)
    # what is said, phoneme for phoneme: a changed pronunciation re-records
    said = [(n, NP.mark_up(t)) for n, t in segs]
    sig = hashlib.sha1(json.dumps([VERSION, nar.voice, nar.speed, said],
                                  ensure_ascii=False).encode()).hexdigest()[:16]
    d = out_dir / nar.voice / book["id"]
    audio_f, time_f = d / f"{cn}.{fmt}", d / f"{cn}.json"
    if not force and audio_f.exists() and time_f.exists():
        try:
            if json.loads(time_f.read_text())["h"] == sig:
                return None
        except (ValueError, KeyError):
            pass
    d.mkdir(parents=True, exist_ok=True)
    parts, marks, at = [], [], 0.0
    gap = np.zeros(int(0.42 * RATE), dtype=np.float32)
    for n, text in segs:
        a = nar.say(text)
        if not len(a):
            continue
        start = at
        parts.append(a)
        at += len(a) / RATE
        marks.append([n, round(start, 2), round(at, 2)])
        parts.append(gap)
        at += len(gap) / RATE
    pcm = np.concatenate([np.zeros(int(0.15 * RATE), dtype=np.float32)] + parts)
    for m in marks:
        m[1] = round(m[1] + 0.15, 2)
        m[2] = round(m[2] + 0.15, 2)
    encode(pcm, audio_f, fmt, bitrate)
    total = round(len(pcm) / RATE, 2)
    time_f.write_text(json.dumps({"d": total, "v": marks, "h": sig},
                                 separators=(",", ":")) + "\n")
    return total


def write_manifest(out_dir, fmt):
    """List what is recorded, voice by voice, for the reader page."""
    voices = {}
    for vdir in sorted(p for p in out_dir.iterdir()
                       if p.is_dir() and p.name != "samples"):
        books = {}
        for bdir in sorted(p for p in vdir.iterdir() if p.is_dir()):
            chs = sorted(int(f.stem) for f in bdir.glob("*.json")
                         if (bdir / f"{f.stem}.{fmt}").exists())
            if chs:
                books[bdir.name] = chs
        if books:
            voices[vdir.name] = {"label": VOICE_NAMES.get(vdir.name, vdir.name),
                                 "books": books}
    prev = {}
    mf = out_dir / "manifest.json"
    if mf.exists():
        try:
            prev = json.loads(mf.read_text())
        except ValueError:
            prev = {}
    manifest = {"version": VERSION, "format": fmt,
                # where the audio lives: "" = beside this file; or a full URL
                # when the recordings are hosted elsewhere
                "base": prev.get("base", ""),
                "default": prev.get("default") if prev.get("default") in voices
                else (next(iter(voices)) if voices else ""),
                "voices": voices}
    mf.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + "\n")
    return manifest


# The voice sampler: real verses chosen for the names in them, then the
# vocabulary of the guide said slowly, so a listener can judge a voice and
# every pronunciation in under a minute.
SAMPLE = [("bereshith", "1", 1), ("bereshith", "1", 2), ("bamidbar", "6", 24),
          ("bamidbar", "6", 25), ("bamidbar", "6", 26), ("tehillim", "23", 1),
          ("mattithyahu", "1", 1), ("yahuchanon", "3", 16)]
SAMPLE_WORDS = ("Yahuah. Aluahim. Yahusha haMashiach. Ruach HaQadash. Yasharal. "
                "Aḇraham, Yahtsḥaq and Ya'aqoḇ. Mosheh and Aharon. Dawiḏ and "
                "Shelomoh. Aliyahu, Yahshayahu and Yahrmeyahu. Yahrushalayim, "
                "Mitsrayim and Tsiyon. Kohen, mal'akim, berith, chesed, chen, "
                "shalom, shamayim, Torah, Shabbath, Pesach. HalleluYah.")


def sample(nar, out_dir, fmt, bitrate):
    import numpy as np
    parts = []
    gap = np.zeros(int(0.45 * RATE), dtype=np.float32)
    for b, c, n in SAMPLE:
        book = json.loads((TEXT_DIR / f"{b}.json").read_text(encoding="utf-8"))
        v = next(x for x in book["chapters"][c]["verses"] if x["n"] == n)
        parts += [nar.say(spoken(v["t"])), gap]
    parts += [gap, nar.say(SAMPLE_WORDS)]
    d = out_dir / "samples"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{nar.voice}.{fmt}"
    pcm = np.concatenate(parts)
    encode(pcm, f, fmt, bitrate)
    print(f"{f}  ({len(pcm) / RATE:.0f} s)")


# ------------------------------------------------------------------- main
def wanted(args):
    order = [b["id"] for b in json.loads(INDEX.read_text(encoding="utf-8"))["books"]]
    jobs = []
    if args.all:
        targets = [(b, None) for b in order]
    else:
        targets = []
        for t in args.targets:
            b, _, spec = t.partition(":")
            if b not in order:
                sys.exit(f"no such book: {b}  (ids are the file names in assets/text)")
            targets.append((b, spec or None))
    for b, spec in targets:
        book = json.loads((TEXT_DIR / f"{b}.json").read_text(encoding="utf-8"))
        chs = sorted(book["chapters"], key=int)
        if spec:
            keep = set()
            for part in spec.split(","):
                lo, _, hi = part.partition("-")
                keep |= set(range(int(lo), int(hi or lo) + 1))
            chs = [c for c in chs if int(c) in keep]
        jobs += [(book, c) for c in chs]
    if args.shard:
        i, n = map(int, args.shard.split("/"))
        jobs = [j for k, j in enumerate(jobs) if k % n == i - 1]
    return jobs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("targets", nargs="*", help="book or book:chapters (bereshith:1-3,12)")
    ap.add_argument("--all", action="store_true", help="every book")
    ap.add_argument("--shard", metavar="i/n", help="take every n-th chapter, part i")
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=0.92,
                    help="1.0 is the voice's own pace; scripture reads well a little slower")
    ap.add_argument("--out", default=str(ROOT / "narration"))
    ap.add_argument("--format", default="mp3", choices=["mp3", "m4a", "opus", "wav"])
    ap.add_argument("--bitrate", default="32k")
    ap.add_argument("--models", default=os.environ.get("BESORAH_KOKORO",
                                                       "~/.cache/besorah-kokoro"))
    ap.add_argument("--force", action="store_true", help="record again even if unchanged")
    ap.add_argument("--plan", action="store_true", help="count words and hours; record nothing")
    ap.add_argument("--manifest", action="store_true",
                    help="only rebuild manifest.json from the recordings in --out")
    ap.add_argument("--sample", action="store_true",
                    help="record the one-minute voice sampler instead of chapters")
    ap.add_argument("--show", action="store_true", help="print what would be spoken, and its phonemes")
    args = ap.parse_args()
    if args.manifest:
        m = write_manifest(Path(args.out), args.format)
        n = sum(len(c) for v in m["voices"].values() for c in v["books"].values())
        print(f"manifest lists {n} chapter(s) in {len(m['voices'])} voice(s).")
        return
    if args.sample:
        sample(Narrator(args.models, args.voice, args.speed), Path(args.out),
               args.format, "48k" if args.bitrate == "32k" else args.bitrate)
        return
    if not (args.all or args.targets):
        ap.error("name a book (bereshith, tehillim:23) or use --all")
    jobs = wanted(args)
    out_dir = Path(args.out)

    if args.plan:
        words = sum(len(t.split()) for book, c in jobs for _, t in segments(book, c))
        hours = words / 150 / 60 / args.speed
        mb = hours * 3600 * int(args.bitrate.rstrip("k")) / 8 / 1024
        print(f"{len(jobs)} chapters · {words:,} words · about {hours:.1f} hours of audio"
              f" · about {mb:,.0f} MB at {args.bitrate}")
        return

    nar = Narrator(args.models, args.voice, args.speed)
    if args.show:
        for book, c in jobs:
            for n, t in segments(book, c):
                print(f"{book['id']} {c}:{n}  {t}\n    {nar.phonemes(t)}")
        return

    done = secs = 0.0
    t0 = time.time()
    try:
        for k, (book, c) in enumerate(jobs, 1):
            total = record(nar, book, c, out_dir, args.format, args.bitrate, args.force)
            if total is None:
                continue
            done += 1
            secs += total
            el = time.time() - t0
            print(f"[{k}/{len(jobs)}] {book['id']} {c}: {total / 60:.1f} min of audio"
                  f"  ({secs / max(el, 1):.1f}× real time)", flush=True)
            if done % 25 == 0:
                write_manifest(out_dir, args.format)
    finally:
        # stopped part-way, the manifest still lists everything finished
        m = write_manifest(out_dir, args.format)
    n = sum(len(c) for v in m["voices"].values() for c in v["books"].values())
    print(f"recorded {int(done)} chapter(s), {secs / 60:.1f} min; manifest lists {n}.")


if __name__ == "__main__":
    main()
