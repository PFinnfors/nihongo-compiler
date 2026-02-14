from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens


def check_verb_conjugation(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Check for verb conjugation issues using GiNZA's morphological analysis.

    Catches:
    - Verbs in a bare stem/uninflected form followed by polite auxiliaries
      that expect a specific conjugation (e.g. 連用形 for ます)
    - Te-form errors (wrong て/た form for verb class)
    """
    errors: list[StructuralError] = []

    for token in doc:
        if token.pos_ != "VERB":
            continue

        inflection = token.morph.get("Inflection")
        if not inflection:
            continue

        # Inflection is a list like ["五段-サ行;連用形-一般"]
        # or ["下一段-バ行;未然形-一般"]
        inflection_str = inflection[0] if inflection else ""

        # Check for verbs tagged with an irregular or error-indicating
        # inflection pattern. GiNZA marks malformed conjugations by
        # assigning unexpected conjugation forms.

        # Look for a verb immediately followed by an auxiliary (AUX)
        # where the verb's conjugation form doesn't match what the
        # auxiliary expects.
        if token.i + 1 < len(doc):
            next_token = doc[token.i + 1]
            if next_token.pos_ == "AUX":
                _check_verb_aux_agreement(
                    token, next_token, inflection_str, errors
                )

    return errors


def _check_verb_aux_agreement(
    verb,
    aux,
    inflection_str: str,
    errors: list[StructuralError],
) -> None:
    """Verify that a verb's conjugation form matches its following auxiliary."""
    # ます requires 連用形 (continuative/masu-stem)
    if aux.lemma_ == "ます" and "連用形" not in inflection_str:
        errors.append(
            StructuralError(
                type="grammar",
                rule="verb-conjugation",
                message=(
                    f"'{verb.text}' needs continuative form (連用形) "
                    f"before ます"
                ),
                suggestion=f"Check the masu-stem of '{verb.lemma_}'",
            )
        )

    # ない requires 未然形 (irrealis/negative stem)
    if aux.lemma_ == "ない" and "未然形" not in inflection_str:
        errors.append(
            StructuralError(
                type="grammar",
                rule="verb-conjugation",
                message=(
                    f"'{verb.text}' needs irrealis form (未然形) "
                    f"before ない"
                ),
                suggestion=f"Check the negative stem of '{verb.lemma_}'",
            )
        )

    # た/だ requires 連用形 (for past tense)
    if aux.lemma_ in ("た", "だ") and "連用形" not in inflection_str:
        # Only flag if it's actually a past tense auxiliary, not copula だ
        if aux.dep_ == "aux":
            errors.append(
                StructuralError(
                    type="grammar",
                    rule="verb-conjugation",
                    message=(
                        f"'{verb.text}' needs continuative form (連用形) "
                        f"before {aux.text}"
                    ),
                    suggestion=f"Check the te/ta-form of '{verb.lemma_}'",
                )
            )
