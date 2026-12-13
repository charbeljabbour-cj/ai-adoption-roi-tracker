"""Unit tests for readiness gates, builder/champion tier progression, and ROI calculations."""

from __future__ import annotations

from pathlib import Path

from ai_adoption_roi.governance import evaluate_champion_tier, evaluate_readiness
from ai_adoption_roi.roi import calculate_use_case_roi, detect_adoption_risks, summarize_portfolio
from ai_adoption_roi.schemas import BuilderProfile, BuilderTier
from ai_adoption_roi.store import PortfolioStore

PORTFOLIO_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_portfolio.json"


def test_readiness_gates_pass_complete_use_case_and_block_incomplete_pilot() -> None:
    store = PortfolioStore(":memory:")
    try:
        store.load_portfolio_json(PORTFOLIO_PATH)
        uc_prod = store.get_use_case("UC-101")
        uc_pilot = store.get_use_case("UC-103")
        assert uc_prod is not None and uc_pilot is not None

        prod_eval = evaluate_readiness(uc_prod)
        assert prod_eval.ready_for_production is True
        assert prod_eval.readiness_pct == 100.0
        assert prod_eval.blockers == []

        pilot_eval = evaluate_readiness(uc_pilot)
        assert pilot_eval.ready_for_production is False
        assert pilot_eval.readiness_pct == 80.0
        assert any("cost_budget_approved" in b for b in pilot_eval.blockers)
    finally:
        store.close()


def test_roi_calculator_and_adoption_risk_detection() -> None:
    store = PortfolioStore(":memory:")
    try:
        store.load_portfolio_json(PORTFOLIO_PATH)
        use_cases = store.list_use_cases()
        builders = store.list_builders()

        uc_101 = store.get_use_case("UC-101")
        assert uc_101 is not None
        roi_101 = calculate_use_case_roi(uc_101)
        assert roi_101.annualized_hours_saved > 4000.0
        assert roi_101.adoption_factor == 0.9
        assert roi_101.realized_net_annual_value_usd > 150000.0
        assert roi_101.payback_months is not None and roi_101.payback_months < 6.0

        alerts = detect_adoption_risks(use_cases)
        assert len(alerts) == 1
        assert alerts[0].use_case_id == "UC-102"
        assert len(alerts[0].reasons) >= 3

        summary = summarize_portfolio(use_cases, builders)
        assert summary.total_use_cases == 4
        assert summary.production_ready_count == 2
        assert summary.tier_counts["champion"] == 2
        assert summary.tier_counts["builder"] == 1
    finally:
        store.close()


def test_builder_tier_progression_thresholds() -> None:
    observer = BuilderProfile(
        member_id="M1",
        display_name="Alex",
        department="Ops",
        region="EMEA",
        modules_completed=1,
        sandbox_builds_shipped=0,
        production_deployments_owned=0,
        peers_mentored=0,
    )
    builder = observer.model_copy(update={"modules_completed": 5, "sandbox_builds_shipped": 2})
    champion = builder.model_copy(
        update={"modules_completed": 8, "production_deployments_owned": 1, "peers_mentored": 3}
    )
    assert evaluate_champion_tier(observer) == BuilderTier.OBSERVER
    assert evaluate_champion_tier(builder) == BuilderTier.BUILDER
    assert evaluate_champion_tier(champion) == BuilderTier.CHAMPION
