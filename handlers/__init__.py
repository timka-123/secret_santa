from .admin import router as admin_router
from .chat import router as chat_router
from .profile import router as profile_router
from .start import router as start_router

__all__ = ["admin_router", "chat_router", "profile_router", "start_router"]
