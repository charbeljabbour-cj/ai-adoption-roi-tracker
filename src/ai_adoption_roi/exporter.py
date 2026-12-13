"""Board-ready Markdown and self-contained HTML executive summary exporters."""

from __future__ import annotations

import html

from ai_adoption_roi.governance import evaluate_readiness
from ai_adoption_roi.roi import calculate_use_case_roi, summarize_portfolio
from ai_adoption_roi.schemas import BuilderProfile, UseCase


def render_markdown_summary(use_cases: list[UseCase], builders: list[BuilderProfile]) -> str:
    """Render an executive Markdown brief covering ROI, readiness gates, and adoption risks."""
    summary = summarize_portfolio(use_cases, builders)
    payback_text = (
        f"{summary.portfolio_payback_months:.1f} months"
        if summary.portfolio_payback_months is not None
        else "N/A"
    )
    dept_header = (
        "| Department | Use Cases | In Production | Hours Saved / Yr "
        "| Realized Net Value (USD) | Builders & Champions |"
    )
    lines: list[str] = [
        "# Enterprise AI Program Executive Summary",
        "",
        "## Portfolio KPIs",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total Use Cases | {summary.total_use_cases} |",
        f"| Production-Ready Use Cases | {summary.production_ready_count} |",
        f"| Annualized Hours Saved (Projected) | {summary.total_annualized_hours_saved:,.1f} hrs |",
        f"| Gross Annual Savings (Projected) | ${summary.total_gross_annual_savings_usd:,.2f} |",
        f"| Annual AI Run Cost (Inference + Ops) | ${summary.total_annual_run_cost_usd:,.2f} |",
        f"| Realized Net Annual Value | ${summary.total_realized_net_annual_value_usd:,.2f} |",
        f"| Portfolio Payback Period | {payback_text} |",
        "",
        "## Department Breakdown",
        "",
        dept_header,
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for dept in summary.departments:
        lines.append(
            f"| {dept.department} | {dept.use_case_count} | {dept.production_count} | "
            f"{dept.annualized_hours_saved:,.1f} | ${dept.realized_net_annual_value_usd:,.2f} | "
            f"{dept.builders_and_champions} |"
        )

    lines.extend(
        [
            "",
            "## Use-Case Readiness & ROI Detail",
            "",
            "| ID | Use Case | Stage | Readiness | Realized Net Value (USD) | Payback |",
            "| --- | --- | --- | ---: | ---: | ---: |",
        ]
    )
    for uc in use_cases:
        readiness = evaluate_readiness(uc)
        roi = calculate_use_case_roi(uc)
        pb = f"{roi.payback_months:.1f} mo" if roi.payback_months is not None else "N/A"
        lines.append(
            f"| {uc.use_case_id} | {uc.name} | {uc.stage.value} | "
            f"{readiness.readiness_pct:.0f}% | ${roi.realized_net_annual_value_usd:,.2f} | {pb} |"
        )

    lines.extend(["", "## At-Risk Post-Launch Deployments", ""])
    if not summary.at_risk_deployments:
        lines.append("No active adoption or retention alerts.")
    else:
        for alert in summary.at_risk_deployments:
            reasons = "; ".join(alert.reasons)
            lines.append(
                f"- **{alert.use_case_id} ({alert.name}, {alert.department})**: "
                f"adoption={alert.adoption_rate_pct:.1f}%, D90={alert.d90_retention_pct:.1f}% "
                f"({reasons})"
            )

    lines.extend(["", "## Builder & Champion Progression", ""])
    for tier, count in summary.tier_counts.items():
        lines.append(f"- **{tier.title()}**: {count}")

    return "\n".join(lines) + "\n"


def render_html_dashboard(use_cases: list[UseCase], builders: list[BuilderProfile]) -> str:
    """Render a self-contained HTML executive dashboard with zero external CDN dependencies."""
    summary = summarize_portfolio(use_cases, builders)
    payback = (
        f"{summary.portfolio_payback_months:.1f} mo"
        if summary.portfolio_payback_months is not None
        else "N/A"
    )

    dept_rows = "\n".join(
        f"<tr><td>{html.escape(d.department)}</td><td>{d.use_case_count}</td>"
        f"<td>{d.production_count}</td><td>{d.annualized_hours_saved:,.1f}</td>"
        f"<td>${d.realized_net_annual_value_usd:,.2f}</td>"
        f"<td>{d.builders_and_champions}</td></tr>"
        for d in summary.departments
    )

    alert_items = (
        "<li>No active adoption or retention alerts.</li>"
        if not summary.at_risk_deployments
        else "\n".join(
            f"<li><strong>{html.escape(a.use_case_id)} ({html.escape(a.name)})</strong>: "
            f"{html.escape('; '.join(a.reasons))}</li>"
            for a in summary.at_risk_deployments
        )
    )

    hours_fmt = f"{summary.total_annualized_hours_saved:,.0f} hrs"
    net_fmt = f"${summary.total_realized_net_annual_value_usd:,.0f}"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Enterprise AI Adoption & ROI Executive Dashboard</title>
<style>
  body {{
    font-family: system-ui, -apple-system, sans-serif;
    margin: 2rem;
    color: #1f2937;
    background: #f8fafc;
  }}
  h1, h2 {{ color: #0f172a; }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
    margin: 1.5rem 0;
  }}
  .card {{
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 1rem;
  }}
  .label {{ font-size: 0.85rem; color: #64748b; }}
  .value {{ font-size: 1.5rem; font-weight: 700; margin-top: 0.35rem; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    margin: 1rem 0;
  }}
  th, td {{ padding: 0.65rem 0.85rem; border-bottom: 1px solid #e2e8f0; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  .alerts {{
    background: #fff7ed;
    border: 1px solid #fdba74;
    border-radius: 10px;
    padding: 1rem 1.5rem;
  }}
</style>
</head>
<body>
  <h1>Enterprise AI Adoption &amp; ROI Executive Dashboard</h1>
  <div class="grid">
    <div class="card">
      <div class="label">Total Use Cases</div>
      <div class="value">{summary.total_use_cases}</div>
    </div>
    <div class="card">
      <div class="label">Production-Ready</div>
      <div class="value">{summary.production_ready_count}</div>
    </div>
    <div class="card">
      <div class="label">Annualized Hours Saved</div>
      <div class="value">{hours_fmt}</div>
    </div>
    <div class="card">
      <div class="label">Realized Net Annual Value</div>
      <div class="value">{net_fmt}</div>
    </div>
    <div class="card">
      <div class="label">Portfolio Payback</div>
      <div class="value">{payback}</div>
    </div>
  </div>
  <h2>Department Rollup</h2>
  <table>
    <thead>
      <tr>
        <th>Department</th>
        <th>Use Cases</th>
        <th>In Production</th>
        <th>Hours Saved / Yr</th>
        <th>Realized Net Value</th>
        <th>Builders &amp; Champions</th>
      </tr>
    </thead>
    <tbody>{dept_rows}</tbody>
  </table>
  <h2>At-Risk Post-Launch Deployments</h2>
  <div class="alerts"><ul>{alert_items}</ul></div>
</body>
</html>
"""
