from collections.abc import AsyncGenerator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from api.models.schemas import (
    StructuralResult,
    ValidateRequest,
)
from api.services.analyzer import analyze
from api.services.explainer import explain
from api.services.program_loader import get_program

router = APIRouter()


async def _sse_stream(req: ValidateRequest) -> AsyncGenerator[str]:
    """Generate SSE events: structural (instant), then explanation (~1-2s)."""
    program = get_program(req.program_id) if req.program_id else None

    # Stage 1: deterministic structural analysis (~200ms)
    structural = analyze(req.input)
    yield f"event: structural\ndata: {structural.model_dump_json()}\n\n"

    # Stage 2: LLM grounded explanation (~1-2s)
    explanation = await explain(req.input, structural, program)
    yield f"event: explanation\ndata: {explanation.model_dump_json()}\n\n"

    yield "event: done\ndata: {}\n\n"


@router.post("/api/validate")
async def validate_input(req: ValidateRequest) -> StreamingResponse:
    return StreamingResponse(
        _sse_stream(req),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/api/validate/structural", response_model=StructuralResult)
async def validate_structural(req: ValidateRequest) -> StructuralResult:
    """Stage 1 only: deterministic structural analysis via GiNZA."""
    return analyze(req.input)
