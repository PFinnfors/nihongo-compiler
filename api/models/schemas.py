from pydantic import BaseModel


class CompilerError(BaseModel):
    type: str  # "grammar", "meaning", or "construct"
    message: str
    suggestion: str | None = None


class ValidateRequest(BaseModel):
    input: str
    program_id: str | None = None


class ValidateResponse(BaseModel):
    passed: bool
    errors: list[CompilerError]
    notes: list[str]


class VocabularyItem(BaseModel):
    japanese: str
    romaji: str
    meaning: str


class Concept(BaseModel):
    name: str
    role: str


class Reference(BaseModel):
    japanese: str
    romaji: str
    english: str


class ProgramSummary(BaseModel):
    id: str
    title: str
    level: int


class ProgramDetail(BaseModel):
    id: str
    title: str
    level: int
    objective: str
    new_concepts: list[Concept]
    vocabulary: list[VocabularyItem]
    reference: Reference
    required_constructs: list[str]
    hints: list[str]


# --- Stage 1: Structural Analysis ---


class StructuralError(BaseModel):
    type: str  # "grammar", "meaning", or "construct"
    rule: str  # machine-readable rule ID, e.g. "animate-existence"
    message: str
    suggestion: str | None = None


class Morpheme(BaseModel):
    surface: str
    lemma: str
    pos: str
    reading: str | None = None


class StructuralResult(BaseModel):
    passed: bool
    errors: list[StructuralError]
    morphemes: list[Morpheme]
    romaji_reading: str
