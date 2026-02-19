from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens

# Polite-form auxiliaries
_POLITE_LEMMAS: set[str] = {"ます", "です"}

# Plain copula (だ) is the main marker of plain form in copular sentences.
# Plain verb endings are harder to detect (they're just the dictionary form),
# so we focus on the copula mismatch as the highest-signal check.
_PLAIN_COPULA_LEMMA = "だ"


def check_formality_mixing(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Detect mixing of polite (です/ます) and plain (だ) forms.

    Catches sentences that use both polite auxiliaries and the plain copula だ.
    This is the most common formality error for beginners.

    Excludes:
    - だ inside なんだ / のだ (explanatory の + だ) — valid with polite forms
    - だ in compound forms like だった, だろう (these get their own AUX tokens)
    """
    errors: list[StructuralError] = []

    polite_tokens: list[spacy.tokens.Token] = []
    plain_copula_tokens: list[spacy.tokens.Token] = []

    for token in doc:
        if token.pos_ != "AUX":
            continue

        if token.lemma_ in _POLITE_LEMMAS:
            polite_tokens.append(token)

        if token.lemma_ == _PLAIN_COPULA_LEMMA:
            # Exclude explanatory のだ / んだ pattern
            if token.i > 0 and doc[token.i - 1].text in ("の", "ん"):
                continue
            plain_copula_tokens.append(token)

    if polite_tokens and plain_copula_tokens:
        polite_forms = ", ".join(
            sorted({t.text for t in polite_tokens})
        )
        errors.append(
            StructuralError(
                type="grammar",
                rule="formality-mixing",
                message=f"Mixing polite ({polite_forms}) and plain (だ) forms",
                suggestion="Use consistent formality: replace だ with です for polite speech",
            )
        )

    return errors
