from pathlib import Path

import yaml

from api.models.schemas import (
    Concept,
    ProgramDetail,
    ProgramSummary,
    Reference,
    VocabularyItem,
)

PROGRAMS_DIR = Path(__file__).resolve().parent.parent.parent / "programs"

_cache: dict[str, ProgramDetail] = {}


def _load_programs() -> None:
    """Load all YAML program files from disk into the cache."""
    if _cache:
        return

    for yaml_path in sorted(PROGRAMS_DIR.glob("*.yaml")):
        with open(yaml_path) as f:
            data = yaml.safe_load(f)

        program = ProgramDetail(
            id=data["id"],
            title=data["title"],
            level=data["level"],
            objective=data["objective"],
            new_concepts=[Concept(**c) for c in data["new_concepts"]],
            vocabulary=[VocabularyItem(**v) for v in data["vocabulary"]],
            reference=Reference(**data["reference"]),
            required_constructs=data["required_constructs"],
            hints=data["hints"],
        )
        _cache[program.id] = program


def get_all_programs() -> list[ProgramSummary]:
    """Return a summary list of every available program, sorted by level."""
    _load_programs()
    return [
        ProgramSummary(id=p.id, title=p.title, level=p.level)
        for p in sorted(_cache.values(), key=lambda p: p.level)
    ]


def get_program(program_id: str) -> ProgramDetail | None:
    """Return full program details by ID, or None if not found."""
    _load_programs()
    return _cache.get(program_id)
