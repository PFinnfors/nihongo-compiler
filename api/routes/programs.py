from fastapi import APIRouter, HTTPException

from api.models.schemas import ProgramDetail, ProgramSummary
from api.services.program_loader import get_all_programs, get_program

router = APIRouter()


@router.get("/api/programs", response_model=list[ProgramSummary])
async def list_programs() -> list[ProgramSummary]:
    return get_all_programs()


@router.get("/api/programs/{program_id}", response_model=ProgramDetail)
async def read_program(program_id: str) -> ProgramDetail:
    program = get_program(program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    return program
