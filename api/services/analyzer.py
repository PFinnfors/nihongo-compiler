from __future__ import annotations

import spacy

from api.models.schemas import Morpheme, StructuralResult
from api.services.romaji import get_romaji_reading, is_romaji, to_japanese
from api.services.rules import run_rules

_nlp: spacy.Language | None = None


def _get_nlp() -> spacy.Language:
    """Lazy-load the GiNZA model (singleton)."""
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("ja_ginza")
    return _nlp


def analyze(input_text: str) -> StructuralResult:
    """Run Stage 1 structural analysis on user input.

    1. Detect romaji → convert to hiragana if needed
    2. Run GiNZA morphological analysis + dependency parsing
    3. Extract romaji reading from GiNZA tokens
    4. Run all validation rules
    5. Return StructuralResult
    """
    text = input_text.strip()
    if not text:
        return StructuralResult(
            passed=True, errors=[], morphemes=[], romaji_reading=""
        )

    # Normalize input for GiNZA
    if is_romaji(text):
        japanese_text = to_japanese(text)
    else:
        japanese_text = text

    nlp = _get_nlp()
    doc = nlp(japanese_text)

    # Extract romaji reading from GiNZA's morphological analysis
    romaji_reading = get_romaji_reading(doc)

    # Build morpheme list for transparency/debugging
    morphemes = [
        Morpheme(
            surface=token.text,
            lemma=token.lemma_,
            pos=token.pos_,
            reading=(token.morph.get("Reading") or [None])[0],
        )
        for token in doc
        if token.pos_ not in ("SPACE",)
    ]

    # Run validation rules
    errors = run_rules(doc)

    return StructuralResult(
        passed=len(errors) == 0,
        errors=errors,
        morphemes=morphemes,
        romaji_reading=romaji_reading,
    )
