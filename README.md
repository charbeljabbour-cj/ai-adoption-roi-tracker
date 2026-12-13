# ai-adoption-roi-tracker

Clean-room Python 3.11+ **Enterprise AI Program Governance & ROI Tracker** built for AI Deployment Lead, Technical Product Manager (PM-T), and Digital Transformation tracks.

Tracks AI use-case intake, mandatory production readiness gates, builder/champion enablement progression, post-launch active-user retention, and conservative adoption-adjusted hours and cost savings, exposed via a typed **FastAPI** API, CLI, and zero-dependency **Markdown + HTML executive report exporter**.

## Architecture

```mermaid
flowchart LR
    A["Use-Case Intake &<br/>Synthetic Portfolio JSON"] --> B["PortfolioStore (SQLite)<br/>+ FastAPI REST API"]
    B --> C["Readiness Gate Engine<br/>(5 Mandatory Production Gates)"]
    C -->|Blocked| D["HTTP 409 + Actionable Blockers"]
    C -->|All Gates Passed| E["Promote to Production"]
    B --> F["Baseline vs Post-AI ROI Calculator<br/>(Hours, Run Cost, Payback, Adoption Factor)"]
    B --> G["Post-Launch Retention Monitor<br/>(MAU, D30/D90 Decay, Override Rate)"]
    B --> H["Builder & Champion Progression<br/>(Observer -> Practitioner -> Builder -> Champion)"]
    F & G & H --> I["Executive Summary Exporter<br/>(Markdown Brief + Standalone HTML Dashboard)"]
```

## Key Capabilities

- **Use-Case Governance & Readiness Gates (`governance.py`, `store.py`)**: Enforces 5 mandatory readiness gates (`data_security_approved`, `eval_baseline_defined`, `sponsor_assigned`, `human_fallback_defined`, `cost_budget_approved`) before promoting a pilot into production.
- **Conservative Adoption-Adjusted ROI Calculator (`roi.py`)**: Computes annualized hours saved, gross annual savings, recurring inference + ops run cost, projected net value, **realized** net value adjusted by active-user adoption rate, payback period in months, and first-year ROI percentage.
- **Post-Launch Adoption & Retention Risk Detection (`roi.py`)**: Automatically flags production/pilot deployments suffering low active adoption (`< 45%`), D90 retention drop (`< 55%` or `>= 20pp` drop from D30), or high weekly human override rates (`>= 25%`).
- **Builder & Champion Enablement Tiers (`governance.py`)**: Objectively computes `observer`, `practitioner`, `builder`, and `champion` cohorts by department and region.
- **Executive Summary Export (`exporter.py`)**: Generates both a board-ready Markdown brief (`executive_summary.md`) and a self-contained HTML dashboard (`executive_dashboard.html`) with zero external CDN dependencies.

## Quickstart

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
# Install package and dev tools
uv sync --extra dev

# Lint, format check, strict type check, and tests
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy src
uv run pytest -v

# Print executive portfolio JSON rollup from the synthetic dataset
uv run roi-tracker summary

# Export board-ready Markdown and standalone HTML executive reports
uv run roi-tracker export-report --out-dir reports

# Start local FastAPI governance & ROI API
uv run roi-tracker serve --host 127.0.0.1 --port 8095
```

## Architecture Decision Records

- [ADR 0001: Adoption-Adjusted Realized ROI Over Naive Full-Adoption Projections](docs/adr/0001-adoption-adjusted-realized-roi.md)
- [ADR 0002: Hard Production Readiness Gates and Objective Champion Progression](docs/adr/0002-production-readiness-gates-and-champion-tiers.md)

## License

MIT License. See [LICENSE](LICENSE).
