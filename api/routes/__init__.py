from fastapi import APIRouter

from api.routes.programs import router as programs_router
from api.routes.validate import router as validate_router

router = APIRouter()
router.include_router(programs_router)
router.include_router(validate_router)
