"""Production readiness gate enforcement and builder/champion tier progression rules."""

from __future__ import annotations

from ai_adoption_roi.schemas import (
    BuilderProfile,
    BuilderTier,
    GateStatus,
    ReadinessEvaluation,
    UseCase,
)

REQUIRED_PRODUCTION_CRITERIA: tuple[str, ...] = (
    "data_security_approved",
    "eval_baseline_defined",
    "sponsor_assigned",
    "human_fallback_defined",
    "cost_budget_approved",
)


def evaluate_readiness(use_case: UseCase) -> ReadinessEvaluation:
    """Check whether all mandatory readiness gates pass before promoting to production."""
    gate_by_name = {g.criterion: g for g in use_case.readiness_gates}
    blockers: list[str] = []
    passed = 0

    for criterion in REQUIRED_PRODUCTION_CRITERIA:
        gate = gate_by_name.get(criterion)
        if gate is None:
            blockers.append(f"Missing required readiness gate: '{criterion}'")
            continue
        if gate.status == GateStatus.PASSED:
            passed += 1
        elif gate.status == GateStatus.NOT_APPLICABLE:
            if gate.justification.strip():
                passed += 1
            else:
                blockers.append(
                    f"Gate '{criterion}' marked not_applicable without written justification"
                )
        else:
            blockers.append(f"Gate '{criterion}' is {gate.status.value} (owner: {gate.owner})")

    # Also catch any custom mandatory gates attached to this use case.
    extra_mandatory = [
        g
        for g in use_case.readiness_gates
        if g.mandatory and g.criterion not in REQUIRED_PRODUCTION_CRITERIA
    ]
    mandatory_total = len(REQUIRED_PRODUCTION_CRITERIA) + len(extra_mandatory)
    for gate in extra_mandatory:
        if gate.status == GateStatus.PASSED or (
            gate.status == GateStatus.NOT_APPLICABLE and gate.justification.strip()
        ):
            passed += 1
        else:
            blockers.append(f"Custom gate '{gate.criterion}' is {gate.status.value}")

    readiness_pct = round((passed / max(1, mandatory_total)) * 100.0, 1)
    return ReadinessEvaluation(
        use_case_id=use_case.use_case_id,
        ready_for_production=len(blockers) == 0,
        passed_count=passed,
        mandatory_total=mandatory_total,
        readiness_pct=readiness_pct,
        blockers=blockers,
    )


def evaluate_champion_tier(profile: BuilderProfile) -> BuilderTier:
    """Compute objective enablement tier from learning, shipped builds, and mentorship."""
    if (
        profile.modules_completed >= 8
        and profile.production_deployments_owned >= 1
        and profile.peers_mentored >= 3
    ):
        return BuilderTier.CHAMPION
    if profile.modules_completed >= 5 and profile.sandbox_builds_shipped >= 2:
        return BuilderTier.BUILDER
    if profile.modules_completed >= 2:
        return BuilderTier.PRACTITIONER
    return BuilderTier.OBSERVER
