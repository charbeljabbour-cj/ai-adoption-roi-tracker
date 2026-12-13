"""Integration tests for FastAPI endpoints and production promotion gate enforcement."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from ai_adoption_roi.api import create_app
from ai_adoption_roi.schemas import GateStatus
from ai_adoption_roi.store import PortfolioStore

PORTFOLIO_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_portfolio.json"


def test_api_enforces_readiness_gates_on_promotion_and_serves_summary() -> None:
    store = PortfolioStore(":memory:")
    store.load_portfolio_json(PORTFOLIO_PATH)
    client = TestClient(create_app(store))

    try:
        assert client.get("/health").status_code == 200
        assert len(client.get("/api/v1/use-cases").json()) == 4

        # UC-103 has pending cost_budget_approved -> promotion must fail with 409 Conflict.
        blocked = client.post("/api/v1/use-cases/UC-103/promote")
        assert blocked.status_code == 409
        assert "cost_budget_approved" in blocked.json()["detail"]

        # Approve the final gate and promote successfully.
        uc_103 = store.get_use_case("UC-103")
        assert uc_103 is not None
        updated_gates = [
            g.model_copy(update={"status": GateStatus.PASSED, "justification": "Approved."})
            if g.criterion == "cost_budget_approved"
            else g
            for g in uc_103.readiness_gates
        ]
        store.upsert_use_case(uc_103.model_copy(update={"readiness_gates": updated_gates}))

        promoted = client.post("/api/v1/use-cases/UC-103/promote")
        assert promoted.status_code == 200
        assert promoted.json()["stage"] == "production"

        summary = client.get("/api/v1/executive-summary").json()
        assert summary["production_ready_count"] == 3
        assert summary["total_realized_net_annual_value_usd"] > 0
    finally:
        store.close()
