"""FastAPI REST API for enterprise AI use-case governance, readiness gates, and ROI reporting."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from ai_adoption_roi.governance import evaluate_readiness
from ai_adoption_roi.roi import calculate_use_case_roi, summarize_portfolio
from ai_adoption_roi.schemas import (
    BuilderProfile,
    PortfolioSummary,
    ReadinessEvaluation,
    RoiCalculation,
    UseCase,
)
from ai_adoption_roi.store import PortfolioStore


def create_app(store: PortfolioStore | None = None) -> FastAPI:
    """Create a FastAPI app wired to the supplied PortfolioStore."""
    active_store = store or PortfolioStore(":memory:")
    app = FastAPI(title="Enterprise AI Adoption & ROI Tracker", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/use-cases", response_model=list[UseCase])
    def list_use_cases(department: str | None = None) -> list[UseCase]:
        return active_store.list_use_cases(department=department)

    @app.post("/api/v1/use-cases", response_model=UseCase, status_code=201)
    def upsert_use_case(body: UseCase) -> UseCase:
        return active_store.upsert_use_case(body)

    @app.get("/api/v1/use-cases/{use_case_id}/readiness", response_model=ReadinessEvaluation)
    def get_readiness(use_case_id: str) -> ReadinessEvaluation:
        uc = active_store.get_use_case(use_case_id)
        if uc is None:
            raise HTTPException(status_code=404, detail=f"Use case '{use_case_id}' not found.")
        return evaluate_readiness(uc)

    @app.post("/api/v1/use-cases/{use_case_id}/promote", response_model=UseCase)
    def promote_use_case(use_case_id: str) -> UseCase:
        try:
            return active_store.promote_to_production(use_case_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from None
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None

    @app.get("/api/v1/use-cases/{use_case_id}/roi", response_model=RoiCalculation)
    def get_roi(use_case_id: str) -> RoiCalculation:
        uc = active_store.get_use_case(use_case_id)
        if uc is None:
            raise HTTPException(status_code=404, detail=f"Use case '{use_case_id}' not found.")
        return calculate_use_case_roi(uc)

    @app.get("/api/v1/builders", response_model=list[BuilderProfile])
    def list_builders() -> list[BuilderProfile]:
        return active_store.list_builders()

    @app.post("/api/v1/builders", response_model=BuilderProfile, status_code=201)
    def upsert_builder(body: BuilderProfile) -> BuilderProfile:
        return active_store.upsert_builder(body)

    @app.get("/api/v1/executive-summary", response_model=PortfolioSummary)
    def executive_summary() -> PortfolioSummary:
        return summarize_portfolio(active_store.list_use_cases(), active_store.list_builders())

    return app
