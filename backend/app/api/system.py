from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/status")
def system_status():
    """
    Honest status of optional integrations, so the frontend never has to
    guess or pretend a capability exists when it doesn't.
    """
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "demo_mode": settings.DEMO_MODE,
        "ai_configured": settings.ai_configured,
        "ai_provider": settings.AI_PROVIDER,
        "network_controller": "mock",  # becomes e.g. "router" once a real adapter is wired up
        "network_controller_is_real": False,
    }
