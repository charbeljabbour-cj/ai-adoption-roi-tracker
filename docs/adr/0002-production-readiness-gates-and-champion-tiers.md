# ADR 0002: Hard Production Readiness Gates and Objective Champion Progression

## Status

Accepted

## Context

Unstructured AI pilots frequently slip into production without security approval, evaluation baselines, human fallback SLAs, or recurring inference budgets. Similarly, "AI champion" labels become subjective unless anchored to observable outputs.

## Decision

1. Require five mandatory readiness gates (`data_security_approved`, `eval_baseline_defined`, `sponsor_assigned`, `human_fallback_defined`, `cost_budget_approved`) before `promote_to_production()` transitions a use case to `production` (HTTP `409 Conflict` when blocked). Criteria marked `not_applicable` require written justification.
2. Derive builder/champion tiers (`observer`, `practitioner`, `builder`, `champion`) deterministically from completed modules, shipped sandbox builds, owned production deployments, and peers mentored.

## Consequences

- Governance checks are enforced consistently via API and CLI rather than scattered slide decks.
- Enablement teams can measure which departments have enough local builders and champions to sustain new AI deployments.
