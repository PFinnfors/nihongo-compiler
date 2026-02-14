from fastapi import APIRouter

from api.models.schemas import (
    StructuralResult,
    ValidateRequest,
    ValidateResponse,
)
from api.services.analyzer import analyze
from api.services.compiler import validate
from api.services.program_loader import get_program

router = APIRouter()


@router.post("/api/validate", response_model=ValidateResponse)
async def validate_input(req: ValidateRequest) -> ValidateResponse:
    program = get_program(req.program_id) if req.program_id else None
    return await validate(req.input, program)


@router.post("/api/validate/structural", response_model=StructuralResult)
async def validate_structural(req: ValidateRequest) -> StructuralResult:
    """Stage 1 only: deterministic structural analysis via GiNZA."""
    return analyze(req.input)
