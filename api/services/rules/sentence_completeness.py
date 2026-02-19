from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens

# POS tags that can serve as a sentence-final predicate.
_PREDICATE_POS: set[str] = {"VERB", "AUX", "ADJ"}


def check_sentence_completeness(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Detect incomplete sentences: dangling particles or missing predicates.

    Catches:
    1. Sentence ends with a particle (ADP) — always dangling
    2. Sentence has no predicate (verb, auxiliary, or adjective) at all
    """
    errors: list[StructuralError] = []

    # Collect non-punctuation, non-whitespace tokens
    content_tokens = [
        t for t in doc if t.pos_ not in ("PUNCT", "SYM", "SPACE")
    ]

    if not content_tokens:
        return errors

    # --- Dangling final particle ---
    last = content_tokens[-1]
    if last.pos_ == "ADP":
        errors.append(
            StructuralError(
                type="grammar",
                rule="sentence-completeness",
                message=f"Sentence ends with particle '{last.text}' — needs a predicate",
                suggestion="Add a verb, adjective, or copula after the particle",
            )
        )

    # --- No predicate at all ---
    # Skip this check for very short inputs (single token) — could be
    # a legitimate noun answer or vocabulary lookup.
    if len(content_tokens) >= 2:
        has_predicate = any(t.pos_ in _PREDICATE_POS for t in content_tokens)
        if not has_predicate:
            errors.append(
                StructuralError(
                    type="grammar",
                    rule="sentence-completeness",
                    message="Sentence has no verb, adjective, or copula",
                    suggestion="Add a predicate to complete the sentence (e.g. です, ます-form verb)",
                )
            )

    return errors
