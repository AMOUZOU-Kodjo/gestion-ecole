"""Point d'entrée de l'API."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    academic,
    auth,
    cash,
    fees,
    followup,
    grades,
    guardians,
    health,
    me,
    messages,
    payments,
    portal,
    public,
    schools,
    students,
    teachers,
    users,
)
from app.core.config import settings
from app.core.errors import ApiError, api_error_handler, validation_error_handler
from app.core.logging import SlowRequestMiddleware, configure_logging

configure_logging(settings.log_level)

app = FastAPI(
    title="API — Gestion de la scolarité",
    version="0.1.0",
    description=(
        "Gestion des frais, encaissements et reçus des écoles privées au Togo. "
        "Les routes métier seront ajoutées au fur et à mesure des jalons M2 à M7."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SlowRequestMiddleware, threshold_ms=settings.slow_request_ms)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.include_router(health.router)
for routeur in (
    me.router,
    auth.router,
    public.router,
    schools.router,
    users.router,
    academic.router,
    fees.router,
    payments.router,
    cash.router,
    followup.router,
    grades.router,
    messages.router,
    portal.router,
    teachers.router,
    guardians.router,
    students.router,
):
    app.include_router(routeur, prefix="/api/v1")
