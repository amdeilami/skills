#!/usr/bin/env python3
"""Persian (Farsi) diacritics helper: dictionary lookup, text analysis and validation.

Subcommands:
  lookup WORD [WORD ...]            diacritized pronunciation candidates for words
  analyze [FILE|-]                  per-word candidates for a whole text; flags homographs/unknowns
  check ORIGINAL DIACRITIZED        verify only marks were added, fix mark order, flag bad placements
  strip [FILE|-]                    remove every diacritic
  tts [FILE|-]                      tune diacritized text for espeak-ng / Piper TTS

Standard library only. The pronunciation dictionary (KaamelDict, ~116k words, GPL) is
downloaded once from Hugging Face into ~/.cache/farsi-diacritics/ on first use.
"""

from __future__ import annotations

import argparse
import ast
import csv
import difflib
import gzip
import json
import os
import re
import sys
import urllib.request
from functools import lru_cache
from pathlib import Path

# ---------------------------------------------------------------------------
# Characters
# ---------------------------------------------------------------------------
FATHA, DAMMA, KASRA = "\u064e", "\u064f", "\u0650"
FATHATAN, DAMMATAN, KASRATAN = "\u064b", "\u064c", "\u064d"
SHADDA, SUKUN = "\u0651", "\u0652"
SUPERSCRIPT_ALEF, HAMZA_ABOVE = "\u0670", "\u0654"
HEH_YEH = "ۀ"  # ezafe on a silent heh, as the Persian Academy writes it
ZWNJ = "\u200c"

VOWEL_FOR = {"a": FATHA, "e": KASRA, "o": DAMMA}
VOWEL_NAME = {FATHA: "a", KASRA: "e", DAMMA: "o"}
VOWEL_MARKS = frozenset((FATHA, DAMMA, KASRA))
TANVIN_MARKS = frozenset((FATHATAN, DAMMATAN, KASRATAN))
# Marks a diacritizer may add. Hamza-above is included because ezafe on a silent heh
# can be written either as U+06C0 or as heh + U+0654.
ADDED_MARKS = frozenset(
    "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653\u0654\u0655\u0670"
)

ALEF, ALEF_MADDA = "ا", "آ"
WAW, YEH, HEH, AIN = "و", "ی", "ه", "ع"
HAMZA_LETTERS = frozenset("ءأإؤئ")  # ء أ إ ؤ ئ
TEH_MARBUTA = "ة"
CONSONANT_SOUND = {
    "ب": "b", "پ": "p", "ت": "t", "ث": "s", "ج": "j",
    "چ": "C", "ح": "h", "خ": "x", "د": "d", "ذ": "z",
    "ر": "r", "ز": "z", "ژ": "Z", "س": "s", "ش": "S",
    "ص": "s", "ض": "z", "ط": "t", "ظ": "z", "غ": "q",
    "ف": "f", "ق": "q", "ک": "k", "گ": "g", "ل": "l",
    "م": "m", "ن": "n",
}
LETTER_NORMALIZATION = str.maketrans({"ي": YEH, "ى": YEH, "ك": "ک"})

WORD_RE = re.compile(
    "[\u0621-\u063a\u0641-\u064a\u064b-\u065f\u066e\u066f\u0670-\u06d3\u06d5"
    "\u06ee\u06ef\u06fa-\u06fc\u06ff\u200c]+"
)
SHORT_VOWELS = ("a", "e", "o")

LEXICON_URL = "https://huggingface.co/datasets/MahtaFetrat/KaamelDict/resolve/main/KaamelDict.csv"
SKILL_DIR = Path(__file__).resolve().parents[1]
HOMOGRAPHS_PATH = SKILL_DIR / "data" / "homographs.tsv"


def normalize_letters(text: str) -> str:
    """Arabic Yeh/Kaf to their Persian forms; collapse ZWNJ runs."""
    return re.sub("\u200c{2,}", ZWNJ, text.translate(LETTER_NORMALIZATION))


def strip_marks(text: str) -> str:
    """Remove every diacritic and turn ezafe-heh forms back into a plain heh."""
    text = text.replace(HEH_YEH, HEH)
    return "".join(ch for ch in text if ch not in ADDED_MARKS)


def base_form(text: str) -> str:
    return normalize_letters(strip_marks(text))


_MARK_RUN_RE = re.compile("[\u064b-\u0652\u0654\u0670]{2,}")
_MARK_ORDER = {HAMZA_ABOVE: 0, SHADDA: 1}


def fix_mark_order(text: str) -> str:
    """Put shadda before the vowel on the same letter.

    Both orders render identically, but Unicode normalization (NFC/NFKC) puts the vowel
    first, and espeak-ng (used by Piper TTS) then reads the shadda aloud as "tashdid".
    """
    return _MARK_RUN_RE.sub(
        lambda m: "".join(sorted(m.group(0), key=lambda ch: _MARK_ORDER.get(ch, 2))), text
    )


def words_of(text: str) -> list[str]:
    tokens = (token.strip(ZWNJ) for token in WORD_RE.findall(text))
    return [token for token in tokens if any(ch not in ADDED_MARKS and ch != ZWNJ for ch in token)]


# ---------------------------------------------------------------------------
# Pronunciation -> diacritized spelling (alignment)
# ---------------------------------------------------------------------------
_INF = 10**6


def _letter_options(word: str, i: int, phones: tuple[str, ...], j: int):
    """Yield (phonemes consumed, marks, cost, tag) for letter word[i] at phones[j:]."""
    letter = word[i]
    initial = i == 0 or word[i - 1] == ZWNJ
    final = i == len(word) - 1 or word[i + 1] == ZWNJ
    rest = phones[j:]

    def starts(*seq: str) -> bool:
        return tuple(rest[: len(seq)]) == seq

    def with_vowel(base_len: int, marks: tuple[str, ...], cost: int, tag: str):
        yield base_len, marks, cost, tag
        if len(rest) > base_len and rest[base_len] in SHORT_VOWELS:
            yield base_len + 1, marks + (VOWEL_FOR[rest[base_len]],), cost, tag

    def consonant(sound: str, tag: str = "c", cost: int = 0):
        if starts(sound, sound):
            yield from with_vowel(2, (SHADDA,), cost, tag)
        if starts(sound):
            yield from with_vowel(1, (), cost, tag)

    if letter == ZWNJ:
        yield 0, (), 0, "zwnj"
    elif letter in CONSONANT_SOUND:
        yield from consonant(CONSONANT_SOUND[letter])
        if letter == "\u0644":  # lam of the Arabic article assimilates: الرحمن ?arrahmAn
            yield 0, (), 2, "silent"
    elif letter == AIN:
        yield from consonant("?")
        yield from with_vowel(0, (), 1, "silent")  # moallem-style transcriptions without ?
    elif letter in HAMZA_LETTERS:
        yield from consonant("?")
        if letter == "ئ":
            yield from consonant("y", cost=1)
        yield 0, (), 1, "silent"
    elif letter == ALEF:
        if initial:
            if starts("?"):
                yield from with_vowel(1, (), 0, "glottal")
            if starts("?", "A"):
                yield 2, (), 1, "long"
            yield from with_vowel(0, (), 1, "glottal")
            yield 0, (), 2, "silent"
        else:
            if starts("A"):
                yield 1, (), 0, "long"
            if final and starts("a", "n") and len(rest) == 2:
                yield 2, (FATHATAN,), 0, "tanvin"
            if starts("?"):
                yield from with_vowel(1, (), 2, "glottal")
            if starts("a"):
                yield 1, (), 2, "short"
            yield 0, (), 2, "silent"
    elif letter == ALEF_MADDA:
        if starts("?", "A"):
            yield 2, (), 0 if initial else 1, "long"
        if starts("A"):
            yield 1, (), 1 if initial else 0, "long"
    elif letter == WAW:
        yield from consonant("v", tag="v")
        if starts("u"):
            yield 1, (), 0, "u"
        if starts("o"):
            yield 1, (), 0, "o"
        if starts("?", "o"):
            yield 2, (), 1, "o"
        yield 0, (), 1, "silent"
    elif letter == YEH:
        yield from consonant("y", tag="y")
        if starts("i"):
            yield 1, (), 0, "i"
        if starts("i", "y", "y"):
            yield from with_vowel(3, (SHADDA,), 0, "iy")
        if starts("i", "y"):
            yield from with_vowel(2, (), 0, "iy")
        if starts("y", "i"):
            yield 2, (), 1, "yi"
        if starts("A"):
            yield 1, (SUPERSCRIPT_ALEF,), 0 if final else 2, "A"
        yield 0, (), 2, "silent"
    elif letter == HEH:
        yield from consonant("h")
        if starts("e"):
            yield 1, (), 0 if final else 2, "silent-e"
        if starts("a") and final:
            yield 1, (), 1, "silent-e"
        yield 0, (), 1, "silent"
    elif letter == TEH_MARBUTA:
        yield from consonant("t")
        if starts("e"):
            yield 1, (), 1, "silent-e"
        yield 0, (), 1, "silent"
    elif letter == HEH_YEH:  # ۀ inside a dictionary word is unusual; treat like heh
        if starts("e"):
            yield 1, (), 1, "silent-e"
        yield 0, (), 1, "silent"


def align(word: str, phones) -> str | None:
    """Insert diacritics into `word` so it spells the pronunciation `phones`.

    `phones` uses the KaamelDict/HomoRich alphabet: a e o (short), A i u (long), S C Z x q ? ...
    Returns None when the pronunciation cannot be matched to the letters.
    """
    letters = normalize_letters(strip_marks(word))
    phones = tuple(p for p in phones if p and p != " ")
    n, m = len(letters), len(phones)

    @lru_cache(maxsize=None)
    def best(i: int, j: int):
        if i == n:
            return (0, ()) if j == m else (_INF, None)
        top = (_INF, None)
        for consumed, marks, cost, tag in _letter_options(letters, i, phones, j):
            sub_cost, sub_path = best(i + 1, j + consumed)
            if sub_path is not None and cost + sub_cost < top[0]:
                top = (cost + sub_cost, ((marks, tag),) + sub_path)
        return top

    cost, path = best(0, 0)
    if path is None:
        return None
    marks = [list(item[0]) for item in path]
    tags = [item[1] for item in path]
    # Diphthongs: kasra + y (ey) and damma + u (ow) get a sukun on the glide letter,
    # the way the Academy writes سِیْر.
    for i in range(1, n):
        prev_vowel = next((mk for mk in marks[i - 1] if mk in VOWEL_MARKS), None)
        if letters[i] == YEH and prev_vowel == KASRA and tags[i] in ("y", "i") and not any(
            mk in VOWEL_MARKS for mk in marks[i]
        ):
            marks[i].append(SUKUN)
        if letters[i] == WAW and prev_vowel == DAMMA and tags[i] == "u":
            marks[i].append(SUKUN)
    return "".join(letter + "".join(mk) for letter, mk in zip(letters, marks))


def add_full_sukun(diacritized: str) -> str:
    """Primer style: also put a sukun on every vowelless consonant inside a word."""
    out = []
    chars = list(diacritized)
    for idx, ch in enumerate(chars):
        out.append(ch)
        if ch in ADDED_MARKS or ch == ZWNJ or ch in (ALEF, ALEF_MADDA):
            continue
        following = []
        k = idx + 1
        while k < len(chars) and chars[k] in ADDED_MARKS:
            following.append(chars[k])
            k += 1
        word_final = k >= len(chars) or chars[k] == ZWNJ
        if word_final or any(mk in VOWEL_MARKS or mk in TANVIN_MARKS or mk == SUKUN for mk in following):
            continue
        if ch in CONSONANT_SOUND or ch in (AIN,) or ch in HAMZA_LETTERS:
            nxt = chars[k] if k < len(chars) else ""
            if nxt and nxt not in (ALEF, WAW, YEH, HEH):  # long vowels / silent heh follow
                out.append(SUKUN)
    return "".join(out)


# ---------------------------------------------------------------------------
# Dictionary
# ---------------------------------------------------------------------------
def _cache_dir() -> Path:
    if os.environ.get("FARSI_DIACRITICS_CACHE"):
        return Path(os.environ["FARSI_DIACRITICS_CACHE"])
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "farsi-diacritics"


@lru_cache(maxsize=1)
def load_lexicon() -> dict[str, list[dict]]:
    cache = _cache_dir()
    compiled = cache / "kaameldict.json.gz"
    if compiled.exists():
        with gzip.open(compiled, "rt", encoding="utf-8") as fh:
            return json.load(fh)

    cache.mkdir(parents=True, exist_ok=True)
    raw = cache / "KaamelDict.csv"
    if not raw.exists():
        print(f"Downloading the pronunciation dictionary (9.5 MB, once) to {raw} ...", file=sys.stderr)
        tmp = raw.with_suffix(".part")
        with urllib.request.urlopen(LEXICON_URL, timeout=120) as response, tmp.open("wb") as out:
            out.write(response.read())
        tmp.replace(raw)

    lexicon: dict[str, list[dict]] = {}
    with raw.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            word = normalize_letters(strip_marks(row["grapheme"].strip())).strip(ZWNJ)
            if not word or " " in word:
                continue
            try:
                prons = ast.literal_eval(row["phoneme"])
                pos = ast.literal_eval(row["POS"]) if row["POS"] else []
                prob = ast.literal_eval(row["prob"]) if row["prob"] else []
            except (ValueError, SyntaxError):
                continue
            entries = lexicon.setdefault(word, [])
            for idx, pron in enumerate(prons):
                phonemes = "".join(p for p in pron if p and p != " ")
                if phonemes and all(e["p"] != phonemes for e in entries):
                    entries.append({
                        "p": phonemes,
                        "pos": pos[idx] if idx < len(pos) else "",
                        "prob": prob[idx] if idx < len(prob) else None,
                    })
    with gzip.open(compiled, "wt", encoding="utf-8") as fh:
        json.dump(lexicon, fh, ensure_ascii=False)
    return lexicon


@lru_cache(maxsize=1)
def load_homographs() -> dict[str, list[str]]:
    table: dict[str, list[str]] = {}
    if HOMOGRAPHS_PATH.exists():
        for line in HOMOGRAPHS_PATH.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                word, variants = line.split("\t")[:2]
                table[word] = variants.split("|")
    return table


SUFFIXES = sorted(
    "هایشان هایتان هایمان "
    "هایش هایت هایم هایی "
    "های ها ترین تر شان تان "
    "مان ان ات ام اش ای یم ید "
    "ند م ت ش ی".split(),
    key=len,
    reverse=True,
)
PREFIXES = ["نمی", "می", "بی", "ن", "ب"]


def drop_linking_yeh_kasra(spelled: str) -> str:
    """No kasra on a final linking ی after ا/و: that ی already is the ezafe (صدای او)."""
    letters = strip_marks(spelled)
    if spelled.endswith(YEH + KASRA) and len(letters) >= 2 and letters[-2] in (ALEF, WAW):
        return spelled[: -len(KASRA)]
    return spelled


def spell(word: str, pron: str) -> str | None:
    spelled = align(word, tuple(pron))
    return drop_linking_yeh_kasra(spelled) if spelled else None


def candidates(word: str, limit: int = 6) -> list[dict]:
    """Diacritized pronunciations of a word from the dictionary (most likely first).

    Readings that are only the ezafe form of another reading (kenAr / kenAre) are dropped:
    ezafe depends on the sentence, not on the word.
    """
    key = normalize_letters(strip_marks(word)).strip(ZWNJ)
    lexicon = load_lexicon()
    entries = lexicon.get(key) or lexicon.get(key.replace(ZWNJ, "")) or []
    prons = {e["p"] for e in entries}
    out, seen = [], set()
    ranked = sorted(entries, key=lambda e: -(e["prob"] or 0))
    for entry in ranked:
        pron = entry["p"]
        if (pron.endswith("ye") and pron[:-2] in prons) or (pron.endswith("e") and pron[:-1] in prons):
            continue
        spelled = spell(key, pron)
        if spelled and spelled not in seen:
            seen.add(spelled)
            out.append({"spelling": spelled, "pron": pron, "pos": entry["pos"], "prob": entry["prob"]})
    return out[:limit]


def stem_candidates(word: str, alternatives: int = 2) -> list[tuple[str, str, str, list[dict]]]:
    """For a word missing from the dictionary, try prefix + stem + suffix splits.

    Returns up to `alternatives` splits, longest stem first (صدا+ی; but جا+های vs جاه+ای
    is genuinely ambiguous, so both are shown).
    """
    key = normalize_letters(strip_marks(word)).strip(ZWNJ)
    pieces = key.split(ZWNJ)
    if len(pieces) > 1:
        # Half-spaced words: prefixes (می‌، نمی‌، بی‌) come first, otherwise the first piece is the stem.
        idx = 1 if pieces[0] in PREFIXES else 0
        stem = pieces[idx]
        found = candidates(stem)
        if found:
            prefix = ZWNJ.join(pieces[:idx]) + (ZWNJ if idx else "")
            suffix = (ZWNJ + ZWNJ.join(pieces[idx + 1:])) if idx + 1 < len(pieces) else ""
            return [(prefix, stem, suffix, found)]
    splits = []
    for prefix in [""] + PREFIXES:
        if prefix and not key.startswith(prefix):
            continue
        body = key[len(prefix):]
        for suffix in [""] + SUFFIXES:
            if suffix and not body.endswith(suffix):
                continue
            stem = body[: len(body) - len(suffix)] if suffix else body
            if (prefix or suffix) and len(stem) >= 2 and all(stem != s[1] for s in splits):
                found = candidates(stem)
                if found:
                    splits.append((prefix, stem, suffix, found))
    splits.sort(key=lambda sp: -len(sp[1]))
    return splits[:alternatives]


# ---------------------------------------------------------------------------
# Text-to-speech tuning (espeak-ng / Piper)
# ---------------------------------------------------------------------------
_STRIPPABLE = VOWEL_MARKS | TANVIN_MARKS - {FATHATAN} | {SUKUN, SHADDA}


def _tts_piece(piece: str) -> str:
    """Adapt one half-space-separated part of a word for espeak-ng."""
    clusters: list[list] = []
    for ch in piece:
        if ch in ADDED_MARKS and clusters:
            clusters[-1][1].append(ch)
        else:
            clusters.append([ch, []])
    if not clusters:
        return piece
    letters = [c[0] for c in clusters]
    # R1: a vowel on a word-initial alef makes espeak lengthen it (اَز -> "āz").
    if letters[0] == ALEF:
        clusters[0][1] = [mk for mk in clusters[0][1] if mk not in VOWEL_MARKS]
    last, last_marks = clusters[-1]
    before = clusters[-2][1] if len(clusters) >= 2 else []
    silent_heh = (last == HEH and not any(mk in VOWEL_MARKS for mk in before)) or last == HEH_YEH
    linking_yeh = last == YEH and len(letters) >= 2 and letters[-2] in (ALEF, WAW) and not any(
        mk in VOWEL_MARKS for mk in before
    )
    # R2: marks inside a word ending in a silent heh (or the ezafe ۀ) break espeak (مَدرِسه -> "madres",
    #     هَمۀ -> "ham"); the bare word plus ۀ is read right.
    # R3: marks on a word ending in a linking ی after ا/و stop espeak from adding the ezafe itself.
    if silent_heh or linking_yeh:
        for cluster in clusters:
            cluster[1] = [mk for mk in cluster[1] if mk not in _STRIPPABLE]
        return "".join(letter + "".join(marks) for letter, marks in clusters)
    # R4: espeak reads pish + و (with or without sokun) as "ov"; the bare و gives the /ow/ ~ /ō/ it
    #     already knows (دوران، روشن، نوروز).
    for i in range(len(clusters) - 1):
        if DAMMA in clusters[i][1] and clusters[i + 1][0] == WAW and not any(
            mk in VOWEL_MARKS for mk in clusters[i + 1][1]
        ):
            clusters[i][1] = [mk for mk in clusters[i][1] if mk != DAMMA]
            clusters[i + 1][1] = [mk for mk in clusters[i + 1][1] if mk != SUKUN]
    tuned = "".join(letter + "".join(marks) for letter, marks in clusters)
    # R5: in a word that keeps marks, espeak gives an unmarked consonant before another consonant
    #     a default "a" (نیمکَت -> "nimakat"); a sokun pins it (نیمْکَت -> "nimkat").
    if any(mk in VOWEL_MARKS or mk == SHADDA for _, marks in clusters for mk in marks):
        tuned = add_full_sukun(tuned)
    return tuned


def tts_friendly(text: str) -> str:
    """Keep the marks espeak-ng benefits from (ezafe, homograph vowels, tashdid, tanvin), drop the rest."""
    def fix(match: re.Match) -> str:
        return ZWNJ.join(_tts_piece(piece) for piece in match.group(0).split(ZWNJ))
    return WORD_RE.sub(fix, fix_mark_order(text))


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def _fmt(cands: list[dict]) -> str:
    parts = []
    for c in cands:
        extra = f", {c['pos']}" if c.get("pos") and c["pos"] != "-" else ""
        parts.append(f"{c['spelling']} ({c['pron']}{extra})")
    return " | ".join(parts)


def describe_word(word: str) -> tuple[str, str]:
    """Return (category, description line) for one word."""
    homographs = load_homographs()
    key = normalize_letters(strip_marks(word)).strip(ZWNJ)
    found = candidates(key)
    if key in homographs:
        variants = [spell(key, v) or v for v in homographs[key]]
        listed = " | ".join(f"{s} ({v})" for s, v in zip(variants, homographs[key]))
        return "homograph", f"{key}  HOMOGRAPH: {listed}  -> decide from context"
    if len(found) > 1:
        return "ambiguous", f"{key}  several readings: {_fmt(found)}"
    if len(found) == 1:
        return "known", f"{key}  {_fmt(found)}"
    splits = stem_candidates(key)
    if splits:
        shown = "  OR  ".join(
            f"{prefix}[{stem}]{suffix}: {_fmt(found[:4])}" for prefix, stem, suffix, found in splits
        )
        return "stem", f"{key}  = {shown}"
    return "unknown", f"{key}  not in dictionary (name, loanword or rare form: use your own judgement)"


def cmd_lookup(args: argparse.Namespace) -> int:
    for word in args.words:
        _, line = describe_word(word)
        print(line)
    return 0


def _read_input(path: str) -> str:
    return sys.stdin.read() if path in ("-", None) else Path(path).read_text(encoding="utf-8")


def cmd_analyze(args: argparse.Namespace) -> int:
    text = _read_input(args.file)
    seen, groups = set(), {"homograph": [], "ambiguous": [], "unknown": [], "stem": [], "known": []}
    for word in words_of(text):
        key = normalize_letters(strip_marks(word))
        if key in seen:
            continue
        seen.add(key)
        category, line = describe_word(key)
        groups[category].append(line)
    titles = {
        "homograph": "Homographs (spelling shared by different words; pick by context)",
        "ambiguous": "Several dictionary readings (pick by context)",
        "unknown": "Not in the dictionary (names, loanwords, rare or colloquial forms)",
        "stem": "Inflected forms (dictionary reading of the stem)",
        "known": "Single dictionary reading (a suggestion; the dictionary has some errors)",
    }
    order = ["homograph", "ambiguous", "unknown", "stem"] + ([] if args.only_ambiguous else ["known"])
    total = len(seen)
    print(f"{total} distinct words: " + ", ".join(f"{len(groups[c])} {c}" for c in groups))
    for category in order:
        if groups[category]:
            print(f"\n## {titles[category]}")
            print("\n".join(groups[category]))
    return 0


def _has_mark(token: str) -> bool:
    return any(ch in ADDED_MARKS for ch in token) or HEH_YEH in token


def _check_rules(text: str) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) about mark placement."""
    errors: list[str] = []
    warnings: list[str] = []
    lexicon = None
    for token in WORD_RE.findall(text):
        chars = list(token)
        # group marks by base letter
        clusters: list[tuple[str, list[str]]] = []
        for ch in chars:
            if ch in ADDED_MARKS:
                if not clusters or clusters[-1][0] == ZWNJ:
                    errors.append(f"{token}: a mark is not attached to a letter")
                    continue
                clusters[-1][1].append(ch)
            else:
                clusters.append((ch, []))
        for idx, (letter, marks) in enumerate(clusters):
            vowels = [mk for mk in marks if mk in VOWEL_MARKS or mk in TANVIN_MARKS]
            if len(vowels) > 1:
                errors.append(f"{token}: two vowel marks on «{letter}»")
            if SUKUN in marks and vowels:
                errors.append(f"{token}: sukun and a vowel on the same letter «{letter}»")
            if FATHATAN in marks and letter not in (ALEF, "ء", TEH_MARBUTA):
                warnings.append(f"{token}: tanvin on «{letter}»; Persian writes it on alef (ـاً)")
            nxt_letter, nxt_marks = clusters[idx + 1] if idx + 1 < len(clusters) else ("", [])
            # A و/ی followed by a long-vowel letter is a consonant (گُوارِش = go-vāreš), not a vowel.
            glide_is_consonant = idx + 2 < len(clusters) and clusters[idx + 2][0] in (ALEF, ALEF_MADDA, WAW, YEH)
            if FATHA in marks and nxt_letter in (ALEF, ALEF_MADDA):
                warnings.append(f"{token}: fatha before «ا» is redundant (the alef already spells /ā/)")
            if KASRA in marks and nxt_letter == YEH and not nxt_marks and not glide_is_consonant:
                warnings.append(
                    f"{token}: kasra before a bare «ی»: drop it for /i/ (بیمار), or put sukun on ی for /ey/ (خِیْلی)"
                )
            if DAMMA in marks and nxt_letter == WAW and not nxt_marks and not glide_is_consonant:
                warnings.append(
                    f"{token}: damma before a bare «و»: drop it for /u/ (روز), or put sukun on و for /ow/"
                )
        last_letter, last_marks = clusters[-1] if clusters else ("", [])
        if (
            last_letter == YEH
            and KASRA in last_marks
            and len(clusters) >= 2
            and clusters[-2][0] in (ALEF, WAW)
        ):
            warnings.append(
                f"{token}: kasra on the linking «ی» after a vowel: the ی already carries the ezafe "
                "(TTS reads it twice)"
            )
        if last_letter == HEH and any(mk in VOWEL_MARKS for mk in last_marks):
            if lexicon is None:
                try:
                    lexicon = load_lexicon()
                except OSError:
                    lexicon = {}
            base = normalize_letters(strip_marks(token)).strip(ZWNJ)
            prons = [e["p"] for e in lexicon.get(base, [])]
            if prons and all(p.endswith("e") and not p.endswith("he") for p in prons):
                warnings.append(f"{token}: vowel on a silent «ه»; write ezafe as «ۀ» (خانۀ من)")
    return errors, warnings


def cmd_check(args: argparse.Namespace) -> int:
    original = Path(args.original).read_text(encoding="utf-8")
    diacritized = Path(args.diacritized).read_text(encoding="utf-8")
    status = 0

    base_original = base_form(original).strip()
    base_output = base_form(diacritized).strip()
    if base_original != base_output:
        status = 1
        a, b = words_of(base_original), words_of(base_output)
        print("ERROR: the text changed beyond diacritics (letters must stay identical):")
        shown = 0
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
            if op != "equal" and shown < 12:
                print(f"  original: {' '.join(a[i1:i2]) or '-'}   output: {' '.join(b[j1:j2]) or '-'}")
                shown += 1
        if a == b:
            print("  (words match; the difference is in punctuation, digits or spacing)")

    fixed = fix_mark_order(diacritized)
    reordered = sum(1 for x, y in zip(diacritized, fixed) if x != y) // 2
    if args.fix and fixed != diacritized:
        Path(args.fix).write_text(fixed, encoding="utf-8")
        print(f"Fixed mark order in {reordered} place(s); wrote {args.fix}")
    elif reordered:
        print(f"NOTE: {reordered} vowel mark(s) come before their shadda; run with --fix OUT to reorder "
              "(needed for TTS; invisible on screen)")

    errors, warnings = _check_rules(fixed)
    if errors:
        status = 1
        print(f"ERRORS ({len(errors)}):")
        for line in errors[:30]:
            print("  " + line)
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for line in warnings[: args.max_warnings]:
            print("  " + line)
        if len(warnings) > args.max_warnings:
            print(f"  ... {len(warnings) - args.max_warnings} more")

    tokens = words_of(fixed)
    needing = [t for t in tokens if _needs_marks(t)]
    marked = [t for t in needing if _has_mark(t)]
    coverage = len(marked) / len(needing) if needing else 1.0
    print(f"Coverage: {len(marked)}/{len(needing)} words whose letters hide a vowel carry diacritics "
          f"({coverage:.0%}); {sum(_has_mark(t) for t in tokens)}/{len(tokens)} words marked in total.")
    unmarked = sorted({strip_marks(t) for t in needing if not _has_mark(t)})
    if unmarked:
        print("Unmarked words that may need marks: " + " ".join(unmarked[:60])
              + (" ..." if len(unmarked) > 60 else ""))
    print("OK" if status == 0 else "FAILED")
    return status


def _needs_marks(token: str) -> bool:
    """False for words whose letters already spell every vowel (بود، دیروز), per the dictionary.

    Short function words every reader knows are treated as not needing marks.
    """
    plain = normalize_letters(strip_marks(token)).strip(ZWNJ)
    if len(plain.replace(ZWNJ, "")) < 3:
        return False
    try:
        found = candidates(plain)
    except OSError:
        return True
    return not found or any(c["spelling"] != plain for c in found)


def cmd_strip(args: argparse.Namespace) -> int:
    sys.stdout.write(strip_marks(_read_input(args.file)))
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    sys.stdout.write(tts_friendly(_read_input(args.file)))
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("lookup", help="dictionary readings of words, as diacritized spellings")
    p.add_argument("words", nargs="+")
    p.set_defaults(func=cmd_lookup)

    p = sub.add_parser("analyze", help="per-word readings for a whole text")
    p.add_argument("file", nargs="?", default="-")
    p.add_argument("--only-ambiguous", action="store_true", help="hide words with a single reading")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("check", help="validate a diacritized text against its original")
    p.add_argument("original")
    p.add_argument("diacritized")
    p.add_argument("--fix", metavar="OUT", help="write a copy with shadda-first mark order")
    p.add_argument("--max-warnings", type=int, default=40)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("strip", help="remove all diacritics")
    p.add_argument("file", nargs="?", default="-")
    p.set_defaults(func=cmd_strip)

    p = sub.add_parser("tts", help="tune diacritized text for espeak-ng / Piper TTS")
    p.add_argument("file", nargs="?", default="-")
    p.set_defaults(func=cmd_tts)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except OSError as exc:  # e.g. offline on first use, before the dictionary is cached
        print(f"Could not load the pronunciation dictionary ({exc}). Diacritize from your own "
              "knowledge and still run `check`.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
