from .analyze import router as analyze_router
from .errors import router as errors_router
from .history import router as history_router
from .menu import router as menu_router
from .profile import router as profile_router
from .start import router as start_router

router = start_router
router.include_router(menu_router)
router.include_router(analyze_router)
router.include_router(profile_router)
router.include_router(history_router)
router.include_router(errors_router)

__all__ = ["router"]
