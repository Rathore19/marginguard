import json
import shutil
from uuid import uuid4
from pathlib import Path

import pytest

from marginguard import hotspot_analysis as hotspot


WORKSPACE_TMP = hotspot.PROJECT_ROOT / ".tmp" / "hotspot_analysis_tests"


class FakeSheetAdapter:
    def __init__(self, existing_current=None, fail=False):
        self.existing_current = existing_current or []
        self.fail = fail
        self.replacements = []
        self.appends = []

    def read_rows(self, tab_name):
        if self.fail:
            raise RuntimeError("sheet unavailable")
        if tab_name == "Current Review":
            return self.existing_current
        return []

    def replace_rows(
        self,
        tab_name,
        rows,
        columns,
        freeze_header=False,
        enable_filter=False,
    ):
        if self.fail:
            raise RuntimeError("sheet unavailable")
        self.replacements.append(
            {
                "tab_name": tab_name,
                "rows": rows,
                "columns": columns,
                "freeze_header": freeze_header,
                "enable_filter": enable_filter,
            }
        )

    def append_rows(self, tab_name, rows, columns):
        if self.fail:
            raise RuntimeError("sheet unavailable")
        self.appends.append({"tab_name": tab_name, "rows": rows, "columns": columns})


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def workspace_tmp_path() -> Path:
    path = WORKSPACE_TMP / uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path


def minimal_result():
    candidate = {
        column: ""
        for column in hotspot.CANDIDATE_COLUMNS
    }
    candidate.update(
        {
            "analysis_run_id": "run_1",
            "analysis_timestamp": "2026-08-07T12:00:00+00:00",
            "candidate_id": "hotspot-orders",
            "classification": "WATCHLIST",
            "recommended_action": "WATCH",
            "input_models": ["stg_orders", "stg_customers"],
            "hotspot_evidence": ["joins orders to customers"],
            "reuse_score": 1,
            "complexity_score": 2,
            "business_coherence_score": 2,
            "consistency_risk_score": 2,
            "performance_score": 0,
            "change_isolation_score": 1,
            "existing_coverage_score": 0,
            "redundancy_risk_score": 1,
            "total_score": 9,
            "implementation_status": "PENDING_REVIEW",
        }
    )
    return {
        "analysis_run_id": "run_1",
        "analysis_timestamp": "2026-08-07T12:00:00+00:00",
        "analysis_status": "SUCCESS",
        "summary": {
            "hotspots_identified": 1,
            "high_priority_candidates": 0,
            "watchlist_candidates": 1,
            "no_action_candidates": 0,
        },
        "candidate_register": [candidate],
        "execution_metadata": {
            "git_branch": "main",
            "git_commit_sha": "abc123",
            "models_analyzed": 3,
        },
        "missing_context": [],
        "warnings": [],
    }


def test_collect_model_files_and_yaml_metadata():
    tmp_path = workspace_tmp_path()
    models_dir = tmp_path / "models"
    try:
        write_file(
            models_dir / "staging" / "stg_orders.sql",
            "select * from {{ source('raw', 'orders') }}",
        )
        write_file(
            models_dir / "intermediate" / "int_orders.sql",
            """
            select
                orders.order_id,
                customers.customer_id
            from {{ ref('stg_orders') }} orders
            left join {{ ref('stg_customers') }} customers
                on orders.customer_id = customers.customer_id
            """,
        )
        write_file(
            models_dir / "staging" / "staging.yml",
            """
version: 2
models:
  - name: stg_orders
    description: Cleaned orders.
    columns:
      - name: order_id
        tests:
          - unique
          - not_null
""",
        )

        models = hotspot.collect_model_files(models_dir)
        metadata, warnings = hotspot.parse_yaml_files(models_dir)

        assert warnings == []
        assert [model.name for model in models] == ["int_orders", "stg_orders"]
        int_orders = next(model for model in models if model.name == "int_orders")
        assert int_orders.layer == "intermediate"
        assert int_orders.refs == ["stg_customers", "stg_orders"]
        assert int_orders.features["joins"] == 1
        assert metadata["models"]["stg_orders"]["description"] == "Cleaned orders."
    finally:
        shutil.rmtree(tmp_path, ignore_errors=True)


def test_candidate_schema_validation_and_stable_serialization():
    result = minimal_result()

    hotspot.validate_candidate_schema(result["candidate_register"])
    first = hotspot.stable_json(result)
    second = hotspot.stable_json(result)

    assert first == second
    assert json.loads(first)["candidate_register"][0]["candidate_id"] == "hotspot-orders"


def test_candidate_sheet_row_maps_lists_to_readable_strings():
    row = hotspot.candidate_to_sheet_row(minimal_result()["candidate_register"][0])

    assert row["input_models"] == "stg_orders; stg_customers"
    assert row["hotspot_evidence"] == "joins orders to customers"
    assert set(row) == set(hotspot.CANDIDATE_COLUMNS)


def test_preserve_reviewer_fields_when_candidate_matches():
    new_rows = [
        {
            "candidate_id": "hotspot-orders",
            "reviewer_decision": "",
            "reviewer_notes": "",
        }
    ]
    existing_rows = [
        {
            "candidate_id": "hotspot-orders",
            "reviewer_decision": "DEFER",
            "reviewer_notes": "Wait for marts.",
        }
    ]

    merged = hotspot.preserve_reviewer_fields(new_rows, existing_rows)

    assert merged[0]["reviewer_decision"] == "DEFER"
    assert merged[0]["reviewer_notes"] == "Wait for marts."


def test_google_sheet_sync_replaces_current_and_appends_history():
    adapter = FakeSheetAdapter(
        existing_current=[
            {
                "candidate_id": "hotspot-orders",
                "reviewer_decision": "APPROVE",
                "reviewer_notes": "Looks reusable.",
            }
        ]
    )

    hotspot.sync_to_google_sheets(minimal_result(), adapter)

    assert adapter.replacements[0]["tab_name"] == "Current Review"
    assert adapter.replacements[0]["freeze_header"] is True
    assert adapter.replacements[0]["enable_filter"] is True
    current_row = adapter.replacements[0]["rows"][0]
    assert current_row["reviewer_decision"] == "APPROVE"
    assert current_row["reviewer_notes"] == "Looks reusable."
    assert [append["tab_name"] for append in adapter.appends] == [
        "Analysis Runs",
        "Candidate History",
    ]
    assert adapter.appends[1]["rows"][0]["analysis_run_id"] == "run_1"
    assert adapter.appends[1]["rows"][0]["candidate_id"] == "hotspot-orders"


def test_run_workflow_preserves_artifact_when_sheets_unavailable():
    tmp_path = workspace_tmp_path()
    result, run_dir, sheet_warning = hotspot.run_workflow(
        run_dbt_parse=False,
        artifacts_dir=tmp_path,
        sync_sheets=True,
        sheet_adapter=FakeSheetAdapter(fail=True),
    )

    assert result["analysis_status"] == "SUCCESS"
    assert sheet_warning is not None
    assert "Google Sheets synchronization failed" in sheet_warning
    assert (run_dir / "analysis_result.json").exists()
    saved = json.loads((run_dir / "analysis_result.json").read_text(encoding="utf-8"))
    assert saved["analysis_run_id"] == result["analysis_run_id"]
    assert any("Google Sheets synchronization failed" in warning for warning in saved["warnings"])
    shutil.rmtree(tmp_path, ignore_errors=True)


def test_validate_candidate_schema_reports_missing_columns():
    with pytest.raises(ValueError):
        hotspot.validate_candidate_schema([{"candidate_id": "missing-fields"}])
