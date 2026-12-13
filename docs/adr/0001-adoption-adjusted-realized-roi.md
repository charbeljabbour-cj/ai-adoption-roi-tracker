# ADR 0001: Adoption-Adjusted Realized ROI Over Naive Full-Adoption Projections

## Status

Accepted

## Context

Enterprise AI business cases routinely calculate annualized hours saved assuming 100% of target users adopt the workflow immediately upon launch. In practice, partial adoption, retention decay between Day 30 and Day 90, and high human override rates cause realized financial impact to lag headline projections while recurring inference and hosting costs accrue in full.

## Decision

1. Calculate both projected `net_annual_value_usd` (gross savings minus recurring inference + infrastructure ops costs) and conservative `realized_net_annual_value_usd` scaled by observed `adoption_factor = min(1.0, monthly_active_users / target_users)` (capped at `0.5` during pilots and `0.0` prior to pilot launch).
2. Run deterministic adoption risk alerts (`detect_adoption_risks`) whenever production adoption falls below 45%, D90 retention drops below 55%, D30-to-D90 decay reaches 20 percentage points, or weekly human override rates exceed 25%.

## Consequences

- Executive sponsors see realistic realized value alongside full-adoption upside, reducing credibility risk in quarterly finance reviews.
- Deployment leads get early warning when post-launch enablement or UX fixes are required to unlock projected ROI.
