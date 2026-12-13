"""CLI for summarizing synthetic portfolios, exporting executive reports, and serving the API."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

from ai_adoption_roi.api import create_app
from ai_adoption_roi.exporter import render_html_dashboard, render_markdown_summary
from ai_adoption_roi.roi import summarize_portfolio
from ai_adoption_roi.store import PortfolioStore


def _default_portfolio() -> Path:
    pkg_root = Path(__file__).resolve().parents[2]
    candidate = pkg_root / "data" / "synthetic_portfolio.json"
    if candidate.is_file():
        return candidate
    return Path.cwd() / "data" / "synthetic_portfolio.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="roi-tracker",
        description="Enterprise AI Adoption, Readiness Governance, and ROI Tracker CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    summary_cmd = sub.add_parser("summary", help="Print JSON executive portfolio summary.")
    summary_cmd.add_argument("--portfolio", type=Path, default=_default_portfolio())

    export_cmd = sub.add_parser(
        "export-report", help="Export Markdown brief and standalone HTML executive dashboard."
    )
    export_cmd.add_argument("--portfolio", type=Path, default=_default_portfolio())
    export_cmd.add_argument("--out-dir", type=Path, default=Path("reports"))

    serve_cmd = sub.add_parser("serve", help="Run the FastAPI governance & ROI API.")
    serve_cmd.add_argument("--portfolio", type=Path, default=_default_portfolio())
    serve_cmd.add_argument("--db", default=":memory:")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8095)

    args = parser.parse_args(argv)
    store = PortfolioStore(":memory:" if args.command != "serve" else args.db)
    try:
        store.load_portfolio_json(args.portfolio)
        use_cases = store.list_use_cases()
        builders = store.list_builders()

        if args.command == "summary":
            print(summarize_portfolio(use_cases, builders).model_dump_json(indent=2))
            return 0

        if args.command == "export-report":
            args.out_dir.mkdir(parents=True, exist_ok=True)
            md_path = args.out_dir / "executive_summary.md"
            html_path = args.out_dir / "executive_dashboard.html"
            md_path.write_text(render_markdown_summary(use_cases, builders), encoding="utf-8")
            html_path.write_text(render_html_dashboard(use_cases, builders), encoding="utf-8")
            print(f"Wrote {md_path} and {html_path}")
            return 0

        if args.command == "serve":
            uvicorn.run(create_app(store), host=args.host, port=args.port)
            return 0
    finally:
        if args.command != "serve":
            store.close()
    return 1


if __name__ == "__main__":
    sys.exit(main())
