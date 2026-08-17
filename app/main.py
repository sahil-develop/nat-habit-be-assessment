from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.auth.router import router as auth_router
from app.core.config import settings
from app.health.router import router as health_router
from app.metrics.collector import ERROR_COUNT, REQUEST_COUNT
from app.metrics.router import router as metrics_router
from app.notifications.router import router as notifications_router
from app.projects.router import router as projects_router
from app.tasks.router import router as tasks_router

app = FastAPI(
    title="TaskFlow API",
    version="1.0.0",
    description="Task management API with background notifications, Redis caching, and authentication.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def track_metrics(request: Request, call_next):
    response = await call_next(request)
    route = request.scope.get("route")
    path = route.path if route else request.url.path
    REQUEST_COUNT.labels(request.method, path, response.status_code).inc()
    if response.status_code >= 500:
        ERROR_COUNT.labels(request.method, path).inc()
    return response


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(tasks_router)
app.include_router(notifications_router)
app.include_router(health_router)
app.include_router(metrics_router)
