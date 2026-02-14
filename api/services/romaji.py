"""Romaji detection, romaji→hiragana conversion, and katakana→romaji conversion.

Uses a built-in mapping table for romaji→hiragana (the mapping is finite and
well-defined) and pykakasi for katakana→romaji.
"""

from __future__ import annotations

import re

import pykakasi

# --- Romaji → Hiragana mapping ---
# Ordered longest-first so greedy matching picks multi-char sequences.

_ROMAJI_TO_HIRAGANA: list[tuple[str, str]] = [
    # Four-char
    ("xtsu", "っ"),
    # Three-char
    ("sha", "しゃ"), ("shi", "し"), ("shu", "しゅ"), ("sho", "しょ"),
    ("chi", "ち"), ("tsu", "つ"),
    ("cha", "ちゃ"), ("chu", "ちゅ"), ("cho", "ちょ"),
    ("nya", "にゃ"), ("nyu", "にゅ"), ("nyo", "にょ"),
    ("hya", "ひゃ"), ("hyu", "ひゅ"), ("hyo", "ひょ"),
    ("mya", "みゃ"), ("myu", "みゅ"), ("myo", "みょ"),
    ("rya", "りゃ"), ("ryu", "りゅ"), ("ryo", "りょ"),
    ("gya", "ぎゃ"), ("gyu", "ぎゅ"), ("gyo", "ぎょ"),
    ("bya", "びゃ"), ("byu", "びゅ"), ("byo", "びょ"),
    ("pya", "ぴゃ"), ("pyu", "ぴゅ"), ("pyo", "ぴょ"),
    ("kya", "きゃ"), ("kyu", "きゅ"), ("kyo", "きょ"),
    ("jya", "じゃ"), ("jyu", "じゅ"), ("jyo", "じょ"),
    # Two-char
    ("ka", "か"), ("ki", "き"), ("ku", "く"), ("ke", "け"), ("ko", "こ"),
    ("sa", "さ"), ("si", "し"), ("su", "す"), ("se", "せ"), ("so", "そ"),
    ("ta", "た"), ("ti", "ち"), ("tu", "つ"), ("te", "て"), ("to", "と"),
    ("na", "な"), ("ni", "に"), ("nu", "ぬ"), ("ne", "ね"), ("no", "の"),
    ("ha", "は"), ("hi", "ひ"), ("hu", "ふ"), ("he", "へ"), ("ho", "ほ"),
    ("ma", "ま"), ("mi", "み"), ("mu", "む"), ("me", "め"), ("mo", "も"),
    ("ya", "や"), ("yu", "ゆ"), ("yo", "よ"),
    ("ra", "ら"), ("ri", "り"), ("ru", "る"), ("re", "れ"), ("ro", "ろ"),
    ("wa", "わ"), ("wi", "ゐ"), ("we", "ゑ"), ("wo", "を"),
    ("ga", "が"), ("gi", "ぎ"), ("gu", "ぐ"), ("ge", "げ"), ("go", "ご"),
    ("za", "ざ"), ("zi", "じ"), ("zu", "ず"), ("ze", "ぜ"), ("zo", "ぞ"),
    ("da", "だ"), ("di", "ぢ"), ("du", "づ"), ("de", "で"), ("do", "ど"),
    ("ba", "ば"), ("bi", "び"), ("bu", "ぶ"), ("be", "べ"), ("bo", "ぼ"),
    ("pa", "ぱ"), ("pi", "ぴ"), ("pu", "ぷ"), ("pe", "ぺ"), ("po", "ぽ"),
    ("fu", "ふ"),
    ("ja", "じゃ"), ("ju", "じゅ"), ("jo", "じょ"),
    # Single-char
    ("a", "あ"), ("i", "い"), ("u", "う"), ("e", "え"), ("o", "お"),
    ("n", "ん"),
]

# Consonants that double to produce っ
_DOUBLE_CONSONANTS = set("kstcgdbpnmrwzjfh")


def is_romaji(text: str) -> bool:
    """Return True if the input is predominantly ASCII (likely romaji)."""
    stripped = text.strip()
    if not stripped:
        return False
    ascii_chars = sum(1 for c in stripped if c.isascii())
    return ascii_chars / len(stripped) > 0.5


def _romaji_segment_to_hiragana(segment: str) -> str:
    """Convert a single romaji word (no spaces) to hiragana."""
    result: list[str] = []
    s = segment.lower()
    i = 0

    while i < len(s):
        # Handle double consonants → っ
        if (
            i + 1 < len(s)
            and s[i] == s[i + 1]
            and s[i] in _DOUBLE_CONSONANTS
        ):
            result.append("っ")
            i += 1
            continue

        # Handle 'n' before consonant or end of string (but not before vowel/y)
        if s[i] == "n" and i + 1 < len(s) and s[i + 1] not in "aiueoy":
            result.append("ん")
            i += 1
            continue

        # Try longest match first
        matched = False
        for rom, hira in _ROMAJI_TO_HIRAGANA:
            if s[i:].startswith(rom):
                # Special case: 'n' at end should be ん, not look for na/ni/etc
                if rom == "n" and i + 1 < len(s) and s[i + 1] in "aiueoy":
                    continue
                result.append(hira)
                i += len(rom)
                matched = True
                break

        if not matched:
            # Pass through unrecognized characters (punctuation, etc.)
            result.append(s[i])
            i += 1

    return "".join(result)


def to_japanese(text: str) -> str:
    """Convert romaji input to hiragana for GiNZA processing."""
    normalized = re.sub(r"\s+", " ", text.strip())
    parts = normalized.split(" ")
    return "".join(_romaji_segment_to_hiragana(p) for p in parts)


# --- Katakana → Romaji via pykakasi ---

_kakasi: pykakasi.kakasi | None = None


def _get_kakasi() -> pykakasi.kakasi:
    global _kakasi
    if _kakasi is None:
        _kakasi = pykakasi.kakasi()
    return _kakasi


def get_romaji_reading(doc) -> str:
    """Extract romaji reading from GiNZA's morphological analysis.

    GiNZA provides katakana readings via token.morph.get("Reading").
    We convert those to romaji via pykakasi.
    """
    kakasi = _get_kakasi()
    segments: list[str] = []

    for token in doc:
        readings = token.morph.get("Reading")
        if readings:
            # morph.get() returns a list; take the first (katakana) reading
            katakana = readings[0]
            converted = kakasi.convert(katakana)
            romaji = "".join(item["hepburn"] for item in converted)
            segments.append(romaji)
        else:
            segments.append(token.text)

    return " ".join(segments)
