from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens

# Case particles that should appear at most once per simple sentence.
# Topic (は) and additive (も) are excluded — they can legitimately repeat
# for contrast (AはBは...) at intermediate level.
_UNIQUE_CASE_PARTICLES: set[str] = {"が", "を"}


def check_double_particle(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Detect duplicate or adjacent identical particles.

    Catches:
    1. Immediately adjacent identical particles (がが, をを, etc.)
    2. The same unique case particle (が, を) used more than once in the sentence
    """
    errors: list[StructuralError] = []

    # --- Adjacent identical particles ---
    prev_token = None
    for token in doc:
        if token.pos_ == "ADP" and prev_token is not None:
            if prev_token.pos_ == "ADP" and prev_token.text == token.text:
                errors.append(
                    StructuralError(
                        type="grammar",
                        rule="double-particle",
                        message=f"Duplicate particle '{token.text}' appears twice in a row",
                        suggestion=f"Remove one '{token.text}'",
                    )
                )
        prev_token = token

    # --- Unique case particles used more than once ---
    particle_positions: dict[str, list[int]] = {}
    for token in doc:
        if token.pos_ == "ADP" and token.text in _UNIQUE_CASE_PARTICLES:
            particle_positions.setdefault(token.text, []).append(token.i)

    for particle, positions in particle_positions.items():
        if len(positions) > 1:
            errors.append(
                StructuralError(
                    type="grammar",
                    rule="double-particle",
                    message=f"Particle '{particle}' appears {len(positions)} times in one sentence",
                    suggestion=f"A simple sentence should have only one '{particle}'",
                )
            )

    return errors
