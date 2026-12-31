from app.presentation.routes.auth import router as auth_router
from app.presentation.routes.family_safe_tickets import router as tickets_router
from app.presentation.routes.pages import router as pages_router
from app.presentation.routes.s_defender_revenue import router as revenue_router

ROUTERS = [
    auth_router,
    tickets_router,
    revenue_router,
    pages_router,  # đặt cuối vì chứa route động /{slug}
]
