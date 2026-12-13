"""Baseline-vs-post-deployment hours/cost ROI calculator and adoption-adjusted portfolio rollups."""

from __future__ import annotations

from ai_adoption_roi.governance import evaluate_champion_tier, evaluate_readiness
from ai_adoption_roi.schemas import (
    AdoptionRiskAlert,
    BuilderProfile,
    BuilderTier,
    DepartmentSummary,
    PortfolioSummary,
    RoiCalculation,
    UseCase,
    UseCaseStage,
)


def calculate_use_case_roi(use_case: UseCase) -> RoiCalculation:
    """Compute conservative annualized hours saved, run cost, payback, and adoption-realized ROI."""
    inp = use_case.roi_inputs
    minutes_saved_per_tx = max(0.0, inp.baseline_minutes_per_tx - inp.post_ai_minutes_per_tx)
    annual_hours = round((inp.monthly_transactions * minutes_saved_per_tx * 12.0) / 60.0, 2)
    gross_savings = round(annual_hours * inp.fully_loaded_hourly_rate_usd, 2)
    annual_run_cost = round(
        (inp.monthly_inference_cost_usd + inp.monthly_infra_ops_cost_usd) * 12.0, 2
    )
    net_annual_value = round(gross_savings - annual_run_cost, 2)

    if use_case.stage == UseCaseStage.PRODUCTION and use_case.adoption is not None:
        adoption_factor = min(
            1.0,
            use_case.adoption.monthly_active_users / max(1, use_case.adoption.target_users),
        )
    elif use_case.stage == UseCaseStage.PILOT and use_case.adoption is not None:
        adoption_factor = min(
            0.5,
            use_case.adoption.monthly_active_users / max(1, use_case.adoption.target_users),
        )
    else:
        adoption_factor = 0.0

    realized_gross = gross_savings * adoption_factor
    realized_net = round(realized_gross - annual_run_cost, 2)

    monthly_net_projected = net_annual_value / 12.0
    payback_months: float | None = None
    if monthly_net_projected > 0.0:
        payback_months = round(inp.one_time_build_cost_usd / monthly_net_projected, 2)

    total_year1_cost = inp.one_time_build_cost_usd + annual_run_cost
    if total_year1_cost > 0.0:
        first_year_roi_pct = round(
            ((gross_savings - total_year1_cost) / total_year1_cost) * 100.0, 2
        )
    else:
        first_year_roi_pct = 0.0

    return RoiCalculation(
        use_case_id=use_case.use_case_id,
        annualized_hours_saved=annual_hours,
        gross_annual_savings_usd=gross_savings,
        annual_run_cost_usd=annual_run_cost,
        net_annual_value_usd=net_annual_value,
        adoption_factor=round(adoption_factor, 4),
        realized_net_annual_value_usd=realized_net,
        payback_months=payback_months,
        first_year_roi_pct=first_year_roi_pct,
    )


def detect_adoption_risks(use_cases: list[UseCase]) -> list[AdoptionRiskAlert]:
    """Identify production or pilot deployments with weak active adoption or retention decay."""
    alerts: list[AdoptionRiskAlert] = []
    for uc in use_cases:
        if uc.stage not in {UseCaseStage.PRODUCTION, UseCaseStage.PILOT} or uc.adoption is None:
            continue
        adopt = uc.adoption
        adoption_rate = round((adopt.monthly_active_users / max(1, adopt.target_users)) * 100.0, 1)
        retention_drop = round(adopt.d30_retention_pct - adopt.d90_retention_pct, 1)
        reasons: list[str] = []

        if uc.stage == UseCaseStage.PRODUCTION and adoption_rate < 45.0:
            reasons.append(f"Active adoption {adoption_rate:.1f}% is below 45% target")
        if adopt.d90_retention_pct < 55.0:
            reasons.append(f"D90 retention {adopt.d90_retention_pct:.1f}% is below 55% floor")
        if retention_drop >= 20.0:
            reasons.append(f"D30->D90 retention dropped by {retention_drop:.1f} percentage points")
        if adopt.weekly_override_rate_pct >= 25.0:
            reasons.append(
                f"Human override rate {adopt.weekly_override_rate_pct:.1f}% "
                "signals model/UX friction"
            )

        if reasons:
            alerts.append(
                AdoptionRiskAlert(
                    use_case_id=uc.use_case_id,
                    name=uc.name,
                    department=uc.department,
                    adoption_rate_pct=adoption_rate,
                    d90_retention_pct=adopt.d90_retention_pct,
                    reasons=reasons,
                )
            )
    return alerts


def summarize_portfolio(
    use_cases: list[UseCase], builders: list[BuilderProfile]
) -> PortfolioSummary:
    """Roll up governance readiness, ROI financials, retention risks, and builder tiers."""
    by_stage: dict[str, int] = {}
    ready_count = 0
    total_hours = 0.0
    total_gross = 0.0
    total_run = 0.0
    total_realized_net = 0.0
    total_build_cost = 0.0
    dept_map: dict[str, dict[str, float | int]] = {}

    for uc in use_cases:
        by_stage[uc.stage.value] = by_stage.get(uc.stage.value, 0) + 1
        readiness = evaluate_readiness(uc)
        if readiness.ready_for_production:
            ready_count += 1
        roi = calculate_use_case_roi(uc)

        total_hours += roi.annualized_hours_saved
        total_gross += roi.gross_annual_savings_usd
        total_run += roi.annual_run_cost_usd
        total_realized_net += roi.realized_net_annual_value_usd
        total_build_cost += uc.roi_inputs.one_time_build_cost_usd

        bucket = dept_map.setdefault(
            uc.department,
            {
                "use_case_count": 0,
                "production_count": 0,
                "hours": 0.0,
                "realized_net": 0.0,
                "builders": 0,
            },
        )
        bucket["use_case_count"] = int(bucket["use_case_count"]) + 1
        if uc.stage == UseCaseStage.PRODUCTION:
            bucket["production_count"] = int(bucket["production_count"]) + 1
        bucket["hours"] = float(bucket["hours"]) + roi.annualized_hours_saved
        bucket["realized_net"] = float(bucket["realized_net"]) + roi.realized_net_annual_value_usd

    tier_counts: dict[str, int] = {t.value: 0 for t in BuilderTier}
    for profile in builders:
        tier = evaluate_champion_tier(profile)
        tier_counts[tier.value] = tier_counts.get(tier.value, 0) + 1
        if tier in {BuilderTier.BUILDER, BuilderTier.CHAMPION}:
            bucket = dept_map.setdefault(
                profile.department,
                {
                    "use_case_count": 0,
                    "production_count": 0,
                    "hours": 0.0,
                    "realized_net": 0.0,
                    "builders": 0,
                },
            )
            bucket["builders"] = int(bucket["builders"]) + 1

    portfolio_payback: float | None = None
    if total_realized_net > 0.0:
        portfolio_payback = round(total_build_cost / (total_realized_net / 12.0), 2)

    departments = [
        DepartmentSummary(
            department=dept,
            use_case_count=int(stats["use_case_count"]),
            production_count=int(stats["production_count"]),
            annualized_hours_saved=round(float(stats["hours"]), 2),
            realized_net_annual_value_usd=round(float(stats["realized_net"]), 2),
            builders_and_champions=int(stats["builders"]),
        )
        for dept, stats in sorted(dept_map.items())
    ]

    return PortfolioSummary(
        total_use_cases=len(use_cases),
        by_stage=dict(sorted(by_stage.items())),
        production_ready_count=ready_count,
        total_annualized_hours_saved=round(total_hours, 2),
        total_gross_annual_savings_usd=round(total_gross, 2),
        total_annual_run_cost_usd=round(total_run, 2),
        total_realized_net_annual_value_usd=round(total_realized_net, 2),
        portfolio_payback_months=portfolio_payback,
        tier_counts=tier_counts,
        at_risk_deployments=detect_adoption_risks(use_cases),
        departments=departments,
    )
