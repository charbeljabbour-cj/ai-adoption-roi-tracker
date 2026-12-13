"""Strict Pydantic v2 domain models for enterprise AI governance, adoption, and ROI tracking."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class UseCaseStage(StrEnum):
    """Lifecycle stages for enterprise AI initiatives."""

    INTAKE = "intake"
    DISCOVERY = "discovery"
    PILOT = "pilot"
    PRODUCTION = "production"
    RETIRED = "retired"


class GateStatus(StrEnum):
    """Assessment state for an individual production readiness gate."""

    PASSED = "passed"
    PENDING = "pending"
    BLOCKED = "blocked"
    NOT_APPLICABLE = "not_applicable"


class BuilderTier(StrEnum):
    """AI enablement and champion progression tiers."""

    OBSERVER = "observer"
    PRACTITIONER = "practitioner"
    BUILDER = "builder"
    CHAMPION = "champion"


class ReadinessGate(BaseModel):
    """Single governance gate required before production promotion."""

    model_config = ConfigDict(extra="forbid")

    criterion: str = Field(min_length=1, max_length=64)
    mandatory: bool = True
    status: GateStatus = GateStatus.PENDING
    owner: str = Field(min_length=1, max_length=128)
    justification: str = Field(default="", max_length=512)


class BaselineRoiInputs(BaseModel):
    """Pre-AI baseline vs post-deployment effort and cost parameters."""

    model_config = ConfigDict(extra="forbid")

    monthly_transactions: int = Field(gt=0)
    baseline_minutes_per_tx: float = Field(gt=0.0)
    post_ai_minutes_per_tx: float = Field(ge=0.0)
    fully_loaded_hourly_rate_usd: float = Field(gt=0.0)
    one_time_build_cost_usd: float = Field(ge=0.0)
    monthly_inference_cost_usd: float = Field(ge=0.0)
    monthly_infra_ops_cost_usd: float = Field(ge=0.0)


class AdoptionSnapshot(BaseModel):
    """Post-launch active-user retention and usage telemetry."""

    model_config = ConfigDict(extra="forbid")

    target_users: int = Field(gt=0)
    monthly_active_users: int = Field(ge=0)
    d30_retention_pct: float = Field(ge=0.0, le=100.0)
    d90_retention_pct: float = Field(ge=0.0, le=100.0)
    weekly_override_rate_pct: float = Field(default=0.0, ge=0.0, le=100.0)


class UseCase(BaseModel):
    """Enterprise AI use case spanning intake, readiness gates, adoption, and ROI."""

    model_config = ConfigDict(extra="forbid")

    use_case_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=160)
    department: str = Field(min_length=1, max_length=64)
    region: str = Field(min_length=1, max_length=32)
    sponsor: str = Field(min_length=1, max_length=128)
    stage: UseCaseStage
    readiness_gates: list[ReadinessGate] = Field(default_factory=list)
    roi_inputs: BaselineRoiInputs
    adoption: AdoptionSnapshot | None = None


class ReadinessEvaluation(BaseModel):
    """Gate evaluation report showing whether a use case is ready for production."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    use_case_id: str
    ready_for_production: bool
    passed_count: int
    mandatory_total: int
    readiness_pct: float
    blockers: list[str]


class RoiCalculation(BaseModel):
    """Deterministic baseline-vs-post-deployment financial and hours-saved calculation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    use_case_id: str
    annualized_hours_saved: float
    gross_annual_savings_usd: float
    annual_run_cost_usd: float
    net_annual_value_usd: float
    adoption_factor: float
    realized_net_annual_value_usd: float
    payback_months: float | None
    first_year_roi_pct: float


class BuilderProfile(BaseModel):
    """Enablement profile tracking builder and champion progression."""

    model_config = ConfigDict(extra="forbid")

    member_id: str = Field(min_length=1, max_length=64)
    display_name: str = Field(min_length=1, max_length=128)
    department: str = Field(min_length=1, max_length=64)
    region: str = Field(min_length=1, max_length=32)
    modules_completed: int = Field(ge=0)
    sandbox_builds_shipped: int = Field(ge=0)
    production_deployments_owned: int = Field(ge=0)
    peers_mentored: int = Field(ge=0)
    tier: BuilderTier = BuilderTier.OBSERVER


class AdoptionRiskAlert(BaseModel):
    """Actionable post-launch adoption or retention warning."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    use_case_id: str
    name: str
    department: str
    adoption_rate_pct: float
    d90_retention_pct: float
    reasons: list[str]


class DepartmentSummary(BaseModel):
    """Department-level rollup of use cases, hours saved, net value, and active champions."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    department: str
    use_case_count: int
    production_count: int
    annualized_hours_saved: float
    realized_net_annual_value_usd: float
    builders_and_champions: int


class PortfolioSummary(BaseModel):
    """Executive rollup across all tracked AI initiatives and enablement cohorts."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    total_use_cases: int
    by_stage: dict[str, int]
    production_ready_count: int
    total_annualized_hours_saved: float
    total_gross_annual_savings_usd: float
    total_annual_run_cost_usd: float
    total_realized_net_annual_value_usd: float
    portfolio_payback_months: float | None
    tier_counts: dict[str, int]
    at_risk_deployments: list[AdoptionRiskAlert]
    departments: list[DepartmentSummary]
