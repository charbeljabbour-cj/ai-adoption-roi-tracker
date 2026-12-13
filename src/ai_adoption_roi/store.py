"""SQLite persistence and synthetic portfolio loader for ai-adoption-roi-tracker."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ai_adoption_roi.governance import evaluate_champion_tier, evaluate_readiness
from ai_adoption_roi.schemas import BuilderProfile, UseCase, UseCaseStage


class PortfolioStore:
    """SQLite-backed store enforcing readiness gates on stage promotion to production."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self._conn.close()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS use_cases (
                    use_case_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS builders (
                    member_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL
                );
                """
            )

    def upsert_use_case(self, use_case: UseCase) -> UseCase:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO use_cases (use_case_id, payload_json)
                VALUES (?, ?)
                ON CONFLICT(use_case_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (use_case.use_case_id, use_case.model_dump_json()),
            )
        return use_case

    def get_use_case(self, use_case_id: str) -> UseCase | None:
        row = self._conn.execute(
            "SELECT payload_json FROM use_cases WHERE use_case_id = ?", (use_case_id,)
        ).fetchone()
        if row is None:
            return None
        return UseCase.model_validate_json(str(row["payload_json"]))

    def list_use_cases(self, *, department: str | None = None) -> list[UseCase]:
        rows = self._conn.execute(
            "SELECT payload_json FROM use_cases ORDER BY use_case_id ASC"
        ).fetchall()
        items = [UseCase.model_validate_json(str(row["payload_json"])) for row in rows]
        if department:
            items = [u for u in items if u.department.lower() == department.lower()]
        return items

    def promote_to_production(self, use_case_id: str) -> UseCase:
        """Promote a use case to production only if all mandatory readiness gates pass."""
        uc = self.get_use_case(use_case_id)
        if uc is None:
            raise KeyError(f"Unknown use case '{use_case_id}'.")
        evaluation = evaluate_readiness(uc)
        if not evaluation.ready_for_production:
            joined = "; ".join(evaluation.blockers)
            raise ValueError(f"Cannot promote '{use_case_id}' to production: {joined}")
        promoted = uc.model_copy(update={"stage": UseCaseStage.PRODUCTION})
        return self.upsert_use_case(promoted)

    def upsert_builder(self, profile: BuilderProfile) -> BuilderProfile:
        computed_tier = evaluate_champion_tier(profile)
        normalized = profile.model_copy(update={"tier": computed_tier})
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO builders (member_id, payload_json)
                VALUES (?, ?)
                ON CONFLICT(member_id) DO UPDATE SET payload_json = excluded.payload_json
                """,
                (normalized.member_id, normalized.model_dump_json()),
            )
        return normalized

    def list_builders(self) -> list[BuilderProfile]:
        rows = self._conn.execute(
            "SELECT payload_json FROM builders ORDER BY member_id ASC"
        ).fetchall()
        return [BuilderProfile.model_validate_json(str(row["payload_json"])) for row in rows]

    def load_portfolio_json(self, path: Path) -> tuple[int, int]:
        """Seed store from a JSON portfolio file containing use_cases and builders lists."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        uc_count = 0
        for item in raw.get("use_cases", []):
            self.upsert_use_case(UseCase.model_validate(item))
            uc_count += 1
        builder_count = 0
        for item in raw.get("builders", []):
            self.upsert_builder(BuilderProfile.model_validate(item))
            builder_count += 1
        return uc_count, builder_count
