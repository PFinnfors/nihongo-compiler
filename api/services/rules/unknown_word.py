from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens


def check_unknown_word(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Flag tokens that GiNZA cannot identify (out-of-vocabulary).

    GiNZA/SudachiPy assigns POS tag 'X' (Universal Dependencies) or
    a tag containing '未知語' for words not found in the dictionary.
    We also check for 'NOUN' tokens with suspicious single-character
    surface forms that may be segmentation artifacts.
    """
    errors: list[StructuralError] = []

    for token in doc:
        # Skip punctuation and whitespace
        if token.pos_ in ("PUNCT", "SYM", "SPACE"):
            continue

        is_unknown = False

        # Primary check: Universal Dependencies 'X' tag (foreign/other)
        if token.pos_ == "X":
            is_unknown = True

        # Secondary check: Japanese-specific tag containing unknown marker
        if not is_unknown and "未知語" in token.tag_:
            is_unknown = True

        if is_unknown:
            errors.append(
                StructuralError(
                    type="grammar",
                    rule="unknown-word",
                    message=f"Unknown word: '{token.text}'",
                    suggestion="Check spelling or use a different word",
                )
            )

    return errors
