from app.services.family_safe.routes.tickets import router as tickets_router
from app.services.s_defender.routes.revenue import router as revenue_router

SERVICE_ROUTERS = [
    tickets_router,
    revenue_router,
]
