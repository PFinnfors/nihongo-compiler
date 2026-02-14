from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens

from api.services.rules.animate_existence import check_animate_existence
from api.services.rules.unknown_word import check_unknown_word
from api.services.rules.verb_conjugation import check_verb_conjugation


class Rule(Protocol):
    def __call__(self, doc: spacy.tokens.Doc) -> list[StructuralError]: ...


ALL_RULES: list[Rule] = [
    check_unknown_word,
    check_animate_existence,
    check_verb_conjugation,
]


def run_rules(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Run all registered validation rules against a GiNZA-analyzed document."""
    errors: list[StructuralError] = []
    for rule in ALL_RULES:
        errors.extend(rule(doc))
    return errors
