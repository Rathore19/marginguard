from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

import duckdb
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DBT_PROJECT_DIR = PROJECT_ROOT / "marginguard_analytics"
MODELS_DIR = DBT_PROJECT_DIR / "models"
PROMPT_PATH = PROJECT_ROOT / "prompts" / "intermediate" / "hotspot_analysis.md"
DEFAULT_ARTIFACTS_DIR = PROJECT_ROOT / "artifacts" / "hotspot_analysis"
DATABASE_PATH = PROJECT_ROOT / "data" / "marginguard.duckdb"

REVIEWER_FIELDS = ["reviewer_decision", "reviewer_notes"]

CANDIDATE_COLUMNS = [
    "analysis_run_id",
    "analysis_timestamp",
    "candidate_id",
    "classification",
    "recommended_action",
    "existing_model",
    "proposed_model",
    "input_models",
    "exact_grain",
    "hotspot_type",
    "hotspot_evidence",
    "reuse_score",
    "complexity_score",
    "business_coherence_score",
    "consistency_risk_score",
    "performance_score",
    "change_isolation_score",
    "existing_coverage_score",
    "redundancy_risk_score",
    "total_score",
    "existing_downstream_consumers",
    "potential_downstream_consumers",
    "intermediate_layer_rationale",
    "existing_intermediate_coverage",
    "recommended_materialization",
    "materialization_justification",
    "required_tests",
    "confidence",
    "risks",
    "assumptions",
    "unresolved_questions",
    "reviewer_decision",
    "reviewer_notes",
    "implementation_status",
]

ANALYSIS_RUN_COLUMNS = [
    "analysis_run_id",
    "analysis_timestamp",
    "project_identifier",
    "git_branch",
    "git_commit_sha",
    "models_analyzed",
    "candidate_count",
    "high_priority_count",
    "watchlist_count",
    "no_action_count",
    "analysis_status",
    "missing_context",
    "notes",
]


@dataclass(frozen=True)
class ModelFile:
    name: str
    layer: str
    path: str
    sql: str
    refs: list[str]
    sources: list[str]
    features: dict[str, int]


@dataclass(frozen=True)
class DbtContext:
    models: list[ModelFile]
    yaml_metadata: dict[str, Any]
    manifest: dict[str, Any] | None
    manifest_available: bool
    warehouse_metadata: dict[str, Any]
    missing_context: list[str]
    warnings: list[str]


class SheetAdapter(Protocol):
    def read_rows(self, tab_name: str) -> list[dict[str, Any]]:
        ...

    def replace_rows(
        self,
        tab_name: str,
        rows: list[dict[str, Any]],
        columns: list[str],
        freeze_header: bool = False,
        enable_filter: bool = False,
    ) -> None:
        ...

    def append_rows(
        self,
        tab_name: str,
        rows: list[dict[str, Any]],
        columns: list[str],
    ) -> None:
        ...


def utc_timestamp() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def stable_json(data: Any) -> str:
    return json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)


def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "unknown"


def model_layer(path: Path) -> str:
    parts = {part.lower() for part in path.parts}
    if "staging" in parts:
        return "staging"
    if "intermediate" in parts:
        return "intermediate"
    if "marts" in parts:
        return "mart"
    return "other"


def find_refs(sql: str) -> list[str]:
    return sorted(set(re.findall(r"ref\(\s*['\"]([^'\"]+)['\"]\s*\)", sql)))


def find_sources(sql: str) -> list[str]:
    pairs = re.findall(
        r"source\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)",
        sql,
    )
    return sorted({f"{schema}.{table}" for schema, table in pairs})


def sql_features(sql: str) -> dict[str, int]:
    lowered = sql.lower()
    return {
        "joins": len(re.findall(r"\bjoin\b", lowered)),
        "unions": len(re.findall(r"\bunion\b", lowered)),
        "filters": len(re.findall(r"\bwhere\b|\bhaving\b", lowered)),
        "aggregations": len(
            re.findall(r"\b(sum|count|avg|min|max)\s*\(", lowered)
        ),
        "window_functions": len(re.findall(r"\bover\s*\(", lowered)),
        "deduplication": len(re.findall(r"\bdistinct\b|\brow_number\s*\(", lowered)),
        "calculations": len(re.findall(r"\bcase\b|[a-z0-9_)]\s*[*+/-]\s*[a-z0-9_(]", lowered)),
    }


def parse_yaml_files(models_dir: Path = MODELS_DIR) -> tuple[dict[str, Any], list[str]]:
    metadata: dict[str, Any] = {"models": {}, "sources": {}, "files": {}}
    warnings: list[str] = []
    for yaml_path in sorted([*models_dir.rglob("*.yml"), *models_dir.rglob("*.yaml")]):
        try:
            parsed = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
        except Exception as exc:  # noqa: BLE001 - preserve context as a warning.
            warnings.append(f"Could not parse YAML {yaml_path}: {exc}")
            continue
        rel_path = str(yaml_path.relative_to(PROJECT_ROOT))
        metadata["files"][rel_path] = parsed
        for model in parsed.get("models", []) or []:
            if "name" in model:
                metadata["models"][model["name"]] = model
        for source in parsed.get("sources", []) or []:
            if "name" in source:
                metadata["sources"][source["name"]] = source
    return metadata, warnings


def collect_model_files(models_dir: Path = MODELS_DIR) -> list[ModelFile]:
    models: list[ModelFile] = []
    if not models_dir.exists():
        return models
    for sql_path in sorted(models_dir.rglob("*.sql")):
        sql = sql_path.read_text(encoding="utf-8")
        models.append(
            ModelFile(
                name=sql_path.stem,
                layer=model_layer(sql_path),
                path=str(sql_path.relative_to(PROJECT_ROOT)),
                sql=sql,
                refs=find_refs(sql),
                sources=find_sources(sql),
                features=sql_features(sql),
            )
        )
    return models


def ensure_manifest(
    dbt_project_dir: Path = DBT_PROJECT_DIR,
    run_parse_if_missing: bool = True,
) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    manifest_path = dbt_project_dir / "target" / "manifest.json"
    warnings: list[str] = []
    missing: list[str] = []

    if not manifest_path.exists() and run_parse_if_missing:
        try:
            subprocess.run(
                ["dbt", "parse"],
                cwd=dbt_project_dir,
                check=True,
                capture_output=True,
                text=True,
            )
        except FileNotFoundError:
            missing.append("dbt executable unavailable; manifest.json was not generated")
        except subprocess.CalledProcessError as exc:
            missing.append("dbt parse failed; manifest.json may be stale or unavailable")
            detail = (exc.stderr or exc.stdout or "").strip()
            if detail:
                warnings.append(detail[-1000:])

    if not manifest_path.exists():
        missing.append("dbt manifest target/manifest.json unavailable")
        return None, missing, warnings

    try:
        return json.loads(manifest_path.read_text(encoding="utf-8")), missing, warnings
    except json.JSONDecodeError as exc:
        missing.append(f"dbt manifest target/manifest.json is unreadable: {exc}")
        return None, missing, warnings


def collect_warehouse_metadata(database_path: Path = DATABASE_PATH) -> tuple[dict[str, Any], list[str]]:
    if not database_path.exists():
        return {}, ["DuckDB database unavailable; warehouse metadata was not collected"]

    metadata: dict[str, Any] = {"database": str(database_path), "relations": {}}
    warnings: list[str] = []
    connection = duckdb.connect(str(database_path), read_only=True)
    try:
        relations = connection.execute(
            """
            select table_schema, table_name
            from information_schema.tables
            where table_schema not in ('information_schema', 'pg_catalog')
            order by table_schema, table_name
            """
        ).fetchall()
        for schema, table in relations:
            relation_name = f"{schema}.{table}"
            try:
                row_count = connection.execute(
                    f'select count(*) from "{schema}"."{table}"'
                ).fetchone()[0]
            except Exception as exc:  # noqa: BLE001 - metadata is best effort.
                row_count = None
                warnings.append(f"Could not collect row count for {relation_name}: {exc}")
            metadata["relations"][relation_name] = {
                "exists": True,
                "approximate_row_count": row_count,
                "size_bytes": None,
            }
    finally:
        connection.close()
    return metadata, warnings


def gather_context(run_dbt_parse: bool = True) -> DbtContext:
    models = collect_model_files()
    yaml_metadata, yaml_warnings = parse_yaml_files()
    manifest, manifest_missing, manifest_warnings = ensure_manifest(
        run_parse_if_missing=run_dbt_parse
    )
    warehouse_metadata, warehouse_warnings = collect_warehouse_metadata()

    missing_context: list[str] = []
    if not any(model.layer == "staging" for model in models):
        missing_context.append("No staging SQL models found")
    if not any(model.layer == "intermediate" for model in models):
        missing_context.append("No intermediate SQL models found")
    if not any(model.layer == "mart" for model in models):
        missing_context.append("No mart SQL models found")
    missing_context.extend(manifest_missing)
    missing_context.extend(warehouse_warnings)

    return DbtContext(
        models=models,
        yaml_metadata=yaml_metadata,
        manifest=manifest,
        manifest_available=manifest is not None,
        warehouse_metadata=warehouse_metadata,
        missing_context=dedupe(missing_context),
        warnings=dedupe(yaml_warnings + manifest_warnings),
    )


def dedupe(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def manifest_downstream_map(manifest: dict[str, Any] | None) -> dict[str, list[str]]:
    downstream: dict[str, list[str]] = {}
    if not manifest:
        return downstream
    nodes = manifest.get("nodes", {})
    model_nodes = {
        node_id: node
        for node_id, node in nodes.items()
        if node_id.startswith("model.")
    }
    name_by_id = {
        node_id: node.get("name", node_id)
        for node_id, node in model_nodes.items()
    }
    for node_id, node in model_nodes.items():
        for dependency in node.get("depends_on", {}).get("nodes", []):
            if dependency in name_by_id:
                downstream.setdefault(name_by_id[dependency], []).append(name_by_id[node_id])
    return {key: sorted(set(value)) for key, value in downstream.items()}


def manifest_materializations(manifest: dict[str, Any] | None) -> dict[str, str]:
    if not manifest:
        return {}
    materializations: dict[str, str] = {}
    for node_id, node in manifest.get("nodes", {}).items():
        if node_id.startswith("model."):
            materializations[node.get("name", node_id)] = (
                node.get("config", {}).get("materialized") or "unknown"
            )
    return materializations


def infer_grain(model_name: str, metadata: dict[str, Any], sql: str) -> str:
    model_meta = metadata.get("models", {}).get(model_name, {})
    description = model_meta.get("description") or ""
    grain_match = re.search(r"one row per ([^.]+)", description, flags=re.IGNORECASE)
    if grain_match:
        return f"one row per {grain_match.group(1).strip()}"
    sql_match = re.search(r"Grain:\s*([^\n*]+)", sql, flags=re.IGNORECASE)
    if sql_match:
        return sql_match.group(1).strip().rstrip(".")
    for column in model_meta.get("columns", []) or []:
        tests = column.get("tests", []) or []
        if "unique" in tests and "not_null" in tests:
            return f"one row per {column.get('name')}"
    return "unknown; requires human confirmation"


def model_test_names(model_name: str, metadata: dict[str, Any]) -> list[str]:
    model_meta = metadata.get("models", {}).get(model_name, {})
    tests: list[str] = []
    for column in model_meta.get("columns", []) or []:
        for test in column.get("tests", []) or []:
            if isinstance(test, str):
                tests.append(f"{column.get('name')}:{test}")
            elif isinstance(test, dict):
                tests.append(f"{column.get('name')}:{next(iter(test))}")
    return sorted(set(tests))


def score_complexity(features: dict[str, int]) -> int:
    signal = (
        features["joins"]
        + features["unions"]
        + features["aggregations"]
        + features["window_functions"]
        + features["deduplication"]
        + min(features["calculations"], 4)
    )
    if signal >= 7:
        return 3
    if signal >= 3:
        return 2
    if signal >= 1:
        return 1
    return 0


def classify(total_score: int, confidence: str) -> str:
    if total_score >= 15 and confidence != "low":
        return "HIGH_PRIORITY"
    if total_score >= 7:
        return "WATCHLIST"
    return "NO_ACTION"


def list_text(values: list[str]) -> str:
    return "; ".join(values)


def build_candidate_for_intermediate(
    model: ModelFile,
    context: DbtContext,
    analysis_run_id: str,
    analysis_timestamp: str,
    downstream: dict[str, list[str]],
    materializations: dict[str, str],
) -> dict[str, Any]:
    downstream_consumers = downstream.get(model.name, [])
    complexity = score_complexity(model.features)
    reuse = 3 if len(downstream_consumers) > 1 else 1 if downstream_consumers else 0
    business_coherence = 2 if infer_grain(model.name, context.yaml_metadata, model.sql) != "unknown; requires human confirmation" else 1
    consistency_risk = 2 if model.features["calculations"] or model.features["joins"] else 1
    performance = 1 if context.warehouse_metadata else 0
    change_isolation = 2 if model.refs else 1
    existing_coverage = 3
    redundancy_risk = 1 if downstream_consumers else 2
    total = sum(
        [
            reuse,
            complexity,
            business_coherence,
            consistency_risk,
            performance,
            change_isolation,
            existing_coverage,
            redundancy_risk,
        ]
    )
    confidence = "medium" if context.manifest_available else "low"
    classification = classify(total, confidence)
    action = "REUSE" if downstream_consumers else "WATCH"
    if classification == "NO_ACTION":
        action = "NO_CHANGE"

    evidence = [
        f"Existing intermediate model {model.name} references {list_text(model.refs) or 'no dbt refs'}.",
        f"SQL feature counts: {model.features}.",
    ]
    if downstream_consumers:
        evidence.append(f"Manifest downstream consumers: {list_text(downstream_consumers)}.")
    else:
        evidence.append("No downstream consumers were found in the available manifest.")

    return {
        "analysis_run_id": analysis_run_id,
        "analysis_timestamp": analysis_timestamp,
        "candidate_id": f"hotspot-{slugify(model.name)}",
        "classification": classification,
        "recommended_action": action,
        "existing_model": model.name,
        "proposed_model": "",
        "input_models": model.refs,
        "exact_grain": infer_grain(model.name, context.yaml_metadata, model.sql),
        "hotspot_type": "existing_intermediate_coverage",
        "hotspot_evidence": evidence,
        "reuse_score": reuse,
        "complexity_score": complexity,
        "business_coherence_score": business_coherence,
        "consistency_risk_score": consistency_risk,
        "performance_score": performance,
        "change_isolation_score": change_isolation,
        "existing_coverage_score": existing_coverage,
        "redundancy_risk_score": redundancy_risk,
        "total_score": total,
        "existing_downstream_consumers": downstream_consumers,
        "potential_downstream_consumers": [],
        "intermediate_layer_rationale": (
            "This model already centralizes cross-source business logic outside "
            "staging while keeping marts from reimplementing joins or calculations."
        ),
        "existing_intermediate_coverage": model.name,
        "recommended_materialization": materializations.get(model.name, "view"),
        "materialization_justification": (
            "Keep the current materialization unless downstream reuse or measured "
            "warehouse metadata shows repeated expensive computation."
        ),
        "required_tests": model_test_names(model.name, context.yaml_metadata),
        "confidence": confidence,
        "risks": ["Downstream reuse may be understated if manifest context is missing."],
        "assumptions": ["Only observable dbt project files and lightweight metadata were used."],
        "unresolved_questions": [
            "Should future marts consume this abstraction directly?"
        ],
        "reviewer_decision": "",
        "reviewer_notes": "",
        "implementation_status": "PENDING_REVIEW",
    }


def build_watchlist_candidate(
    context: DbtContext,
    analysis_run_id: str,
    analysis_timestamp: str,
) -> dict[str, Any] | None:
    staging_refs = sorted(model.name for model in context.models if model.layer == "staging")
    if len(staging_refs) < 2:
        return None
    relationship_tests = [
        test
        for model_name in staging_refs
        for test in model_test_names(model_name, context.yaml_metadata)
        if "relationships" in test
    ]
    if not relationship_tests:
        return None
    total = 8
    return {
        "analysis_run_id": analysis_run_id,
        "analysis_timestamp": analysis_timestamp,
        "candidate_id": "hotspot-staging-relationship-clusters",
        "classification": "WATCHLIST",
        "recommended_action": "WATCH",
        "existing_model": "",
        "proposed_model": "",
        "input_models": staging_refs,
        "exact_grain": "not proposed; relationship cluster requires human review",
        "hotspot_type": "potential_reusable_join_cluster",
        "hotspot_evidence": [
            "Staging YAML contains relationship tests that identify reusable joins.",
            "No architecture change is recommended without downstream mart evidence.",
        ],
        "reuse_score": 1,
        "complexity_score": 1,
        "business_coherence_score": 1,
        "consistency_risk_score": 2,
        "performance_score": 0,
        "change_isolation_score": 1,
        "existing_coverage_score": 1,
        "redundancy_risk_score": 1,
        "total_score": total,
        "existing_downstream_consumers": [],
        "potential_downstream_consumers": [],
        "intermediate_layer_rationale": (
            "Relationship clusters may become intermediate candidates only when "
            "multiple downstream marts need the same business-grain join."
        ),
        "existing_intermediate_coverage": "",
        "recommended_materialization": "view",
        "materialization_justification": "Watchlist only; no materialization change proposed.",
        "required_tests": relationship_tests,
        "confidence": "low",
        "risks": ["Creating a model from relationships alone could over-abstract the project."],
        "assumptions": ["Future mart needs are not inferred without evidence."],
        "unresolved_questions": ["Which marts will reuse these relationship paths?"],
        "reviewer_decision": "",
        "reviewer_notes": "",
        "implementation_status": "PENDING_REVIEW",
    }


def architecture_lineage(context: DbtContext) -> list[str]:
    lines: list[str] = []
    for model in sorted(context.models, key=lambda item: (item.layer, item.name)):
        upstream = model.refs or model.sources or ["source/raw"]
        lines.append(f"{list_text(upstream)} -> {model.name} ({model.layer})")
    return lines


def run_analysis(context: DbtContext, prompt_text: str, analysis_run_id: str) -> dict[str, Any]:
    analysis_timestamp = utc_timestamp()
    downstream = manifest_downstream_map(context.manifest)
    materializations = manifest_materializations(context.manifest)
    candidates = [
        build_candidate_for_intermediate(
            model=model,
            context=context,
            analysis_run_id=analysis_run_id,
            analysis_timestamp=analysis_timestamp,
            downstream=downstream,
            materializations=materializations,
        )
        for model in context.models
        if model.layer == "intermediate"
    ]
    watchlist = build_watchlist_candidate(context, analysis_run_id, analysis_timestamp)
    if watchlist:
        candidates.append(watchlist)

    high_priority = sum(1 for row in candidates if row["classification"] == "HIGH_PRIORITY")
    watchlist_count = sum(1 for row in candidates if row["classification"] == "WATCHLIST")
    no_action = sum(1 for row in candidates if row["classification"] == "NO_ACTION")
    layer_counts = {
        "staging": sum(1 for model in context.models if model.layer == "staging"),
        "intermediate": sum(1 for model in context.models if model.layer == "intermediate"),
        "mart": sum(1 for model in context.models if model.layer == "mart"),
    }
    observations = [
        "Existing intermediate abstractions are evaluated before proposing new models.",
        "Manifest lineage is used when available; missing manifest context lowers confidence.",
        "Warehouse metadata is best effort and does not block architecture review.",
    ]

    return {
        "analysis_run_id": analysis_run_id,
        "analysis_timestamp": analysis_timestamp,
        "analysis_status": "SUCCESS",
        "prompt_path": str(PROMPT_PATH.relative_to(PROJECT_ROOT)),
        "prompt_sha256": __import__("hashlib").sha256(prompt_text.encode("utf-8")).hexdigest(),
        "summary": {
            "staging_models_analyzed": layer_counts["staging"],
            "existing_intermediate_models_analyzed": layer_counts["intermediate"],
            "marts_considered": layer_counts["mart"],
            "hotspots_identified": len(candidates),
            "high_priority_candidates": high_priority,
            "watchlist_candidates": watchlist_count,
            "no_action_candidates": no_action,
            "major_missing_context": context.missing_context,
            "architectural_observations": observations,
        },
        "architecture_map": {
            "lineage": architecture_lineage(context),
            "model_features": {
                model.name: {
                    "layer": model.layer,
                    "path": model.path,
                    "refs": model.refs,
                    "sources": model.sources,
                    "features": model.features,
                }
                for model in context.models
            },
        },
        "candidate_register": candidates,
        "execution_metadata": {
            "project_root": str(PROJECT_ROOT),
            "dbt_project_dir": str(DBT_PROJECT_DIR),
            "git_branch": git_value(["git", "branch", "--show-current"]),
            "git_commit_sha": git_value(["git", "rev-parse", "HEAD"]),
            "models_analyzed": len(context.models),
            "manifest_available": context.manifest_available,
            "warehouse_metadata_available": bool(context.warehouse_metadata),
        },
        "warnings": context.warnings,
        "missing_context": context.missing_context,
    }


def git_value(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except Exception:  # noqa: BLE001 - metadata should not fail analysis.
        return ""
    return result.stdout.strip()


def validate_candidate_schema(candidates: list[dict[str, Any]]) -> None:
    missing_by_candidate: dict[str, list[str]] = {}
    for candidate in candidates:
        missing = [column for column in CANDIDATE_COLUMNS if column not in candidate]
        if missing:
            missing_by_candidate[candidate.get("candidate_id", "<unknown>")] = missing
    if missing_by_candidate:
        raise ValueError(f"Candidate schema validation failed: {missing_by_candidate}")


def normalize_sheet_value(value: Any) -> Any:
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    return value


def candidate_to_sheet_row(candidate: dict[str, Any]) -> dict[str, Any]:
    return {column: normalize_sheet_value(candidate.get(column, "")) for column in CANDIDATE_COLUMNS}


def analysis_run_row(result: dict[str, Any]) -> dict[str, Any]:
    summary = result["summary"]
    metadata = result["execution_metadata"]
    return {
        "analysis_run_id": result["analysis_run_id"],
        "analysis_timestamp": result["analysis_timestamp"],
        "project_identifier": "marginguard",
        "git_branch": metadata.get("git_branch", ""),
        "git_commit_sha": metadata.get("git_commit_sha", ""),
        "models_analyzed": metadata.get("models_analyzed", 0),
        "candidate_count": summary["hotspots_identified"],
        "high_priority_count": summary["high_priority_candidates"],
        "watchlist_count": summary["watchlist_candidates"],
        "no_action_count": summary["no_action_candidates"],
        "analysis_status": result["analysis_status"],
        "missing_context": "; ".join(result["missing_context"]),
        "notes": "Manual intermediate-layer hotspot analysis.",
    }


def preserve_reviewer_fields(
    new_rows: list[dict[str, Any]],
    existing_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    existing_by_candidate = {
        str(row.get("candidate_id", "")): row
        for row in existing_rows
        if row.get("candidate_id")
    }
    merged: list[dict[str, Any]] = []
    for row in new_rows:
        updated = dict(row)
        existing = existing_by_candidate.get(str(row.get("candidate_id", "")))
        if existing:
            for field in REVIEWER_FIELDS:
                if existing.get(field):
                    updated[field] = existing[field]
        merged.append(updated)
    return merged


def sync_to_google_sheets(
    result: dict[str, Any],
    adapter: SheetAdapter,
    current_review_tab: str = "Current Review",
    analysis_runs_tab: str = "Analysis Runs",
    candidate_history_tab: str = "Candidate History",
) -> None:
    candidate_rows = [
        candidate_to_sheet_row(candidate)
        for candidate in result["candidate_register"]
    ]
    existing_current_review = adapter.read_rows(current_review_tab)
    current_review_rows = preserve_reviewer_fields(
        candidate_rows,
        existing_current_review,
    )
    adapter.replace_rows(
        current_review_tab,
        current_review_rows,
        CANDIDATE_COLUMNS,
        freeze_header=True,
        enable_filter=True,
    )
    adapter.append_rows(
        analysis_runs_tab,
        [analysis_run_row(result)],
        ANALYSIS_RUN_COLUMNS,
    )
    adapter.append_rows(
        candidate_history_tab,
        candidate_rows,
        CANDIDATE_COLUMNS,
    )


class GoogleSheetsAdapter:
    def __init__(
        self,
        spreadsheet_id: str,
        credentials_path: str | None = None,
    ) -> None:
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
            import google.auth
        except ImportError as exc:
            raise RuntimeError(
                "Google Sheets sync requires `pip install -e \".[sheets]\"`."
            ) from exc

        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        if credentials_path:
            credentials = service_account.Credentials.from_service_account_file(
                credentials_path,
                scopes=scopes,
            )
        else:
            credentials, _ = google.auth.default(scopes=scopes)
        self.spreadsheet_id = spreadsheet_id
        self.service = build("sheets", "v4", credentials=credentials)

    def read_rows(self, tab_name: str) -> list[dict[str, Any]]:
        values = (
            self.service.spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range=f"'{tab_name}'")
            .execute()
            .get("values", [])
        )
        if not values:
            return []
        headers = values[0]
        return [
            {header: row[index] if index < len(row) else "" for index, header in enumerate(headers)}
            for row in values[1:]
        ]

    def replace_rows(
        self,
        tab_name: str,
        rows: list[dict[str, Any]],
        columns: list[str],
        freeze_header: bool = False,
        enable_filter: bool = False,
    ) -> None:
        self._ensure_sheet(tab_name)
        values = [columns] + [[row.get(column, "") for column in columns] for row in rows]
        self.service.spreadsheets().values().clear(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{tab_name}'",
            body={},
        ).execute()
        self.service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{tab_name}'!A1",
            valueInputOption="RAW",
            body={"values": values},
        ).execute()
        requests: list[dict[str, Any]] = []
        sheet_id = self._sheet_id(tab_name)
        if freeze_header:
            requests.append(
                {
                    "updateSheetProperties": {
                        "properties": {
                            "sheetId": sheet_id,
                            "gridProperties": {"frozenRowCount": 1},
                        },
                        "fields": "gridProperties.frozenRowCount",
                    }
                }
            )
        if enable_filter and values:
            requests.append(
                {
                    "setBasicFilter": {
                        "filter": {
                            "range": {
                                "sheetId": sheet_id,
                                "startRowIndex": 0,
                                "endRowIndex": len(values),
                                "startColumnIndex": 0,
                                "endColumnIndex": len(columns),
                            }
                        }
                    }
                }
            )
        if requests:
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={"requests": requests},
            ).execute()

    def append_rows(
        self,
        tab_name: str,
        rows: list[dict[str, Any]],
        columns: list[str],
    ) -> None:
        self._ensure_sheet(tab_name)
        existing = self.read_rows(tab_name)
        if not existing:
            values = [columns]
        else:
            values = []
        values.extend([[row.get(column, "") for column in columns] for row in rows])
        self.service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{tab_name}'!A1",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": values},
        ).execute()

    def _spreadsheet(self) -> dict[str, Any]:
        return (
            self.service.spreadsheets()
            .get(spreadsheetId=self.spreadsheet_id)
            .execute()
        )

    def _sheet_id(self, tab_name: str) -> int:
        for sheet in self._spreadsheet().get("sheets", []):
            properties = sheet.get("properties", {})
            if properties.get("title") == tab_name:
                return int(properties["sheetId"])
        raise RuntimeError(f"Sheet tab {tab_name!r} was not found after creation")

    def _ensure_sheet(self, tab_name: str) -> None:
        titles = {
            sheet.get("properties", {}).get("title")
            for sheet in self._spreadsheet().get("sheets", [])
        }
        if tab_name in titles:
            return
        self.service.spreadsheets().batchUpdate(
            spreadsheetId=self.spreadsheet_id,
            body={"requests": [{"addSheet": {"properties": {"title": tab_name}}}]},
        ).execute()


def write_artifacts(result: dict[str, Any], artifacts_dir: Path) -> Path:
    run_dir = artifacts_dir / result["analysis_run_id"]
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "analysis_result.json").write_text(stable_json(result) + "\n", encoding="utf-8")
    (run_dir / "candidate_register.json").write_text(
        stable_json(result["candidate_register"]) + "\n",
        encoding="utf-8",
    )
    (run_dir / "summary.md").write_text(render_summary(result), encoding="utf-8")
    return run_dir


def render_summary(result: dict[str, Any]) -> str:
    summary = result["summary"]
    lines = [
        f"# Intermediate Hotspot Analysis {result['analysis_run_id']}",
        "",
        f"* Status: {result['analysis_status']}",
        f"* Timestamp: {result['analysis_timestamp']}",
        f"* Staging models analyzed: {summary['staging_models_analyzed']}",
        f"* Existing intermediate models analyzed: {summary['existing_intermediate_models_analyzed']}",
        f"* Marts considered: {summary['marts_considered']}",
        f"* Hotspots identified: {summary['hotspots_identified']}",
        f"* High priority: {summary['high_priority_candidates']}",
        f"* Watchlist: {summary['watchlist_candidates']}",
        f"* No action: {summary['no_action_candidates']}",
        "",
        "## Missing Context",
        "",
    ]
    lines.extend(f"* {item}" for item in summary["major_missing_context"] or ["None"])
    lines.extend(["", "## Observations", ""])
    lines.extend(f"* {item}" for item in summary["architectural_observations"])
    lines.extend(["", "## Candidates", ""])
    for candidate in result["candidate_register"]:
        lines.append(
            f"* {candidate['candidate_id']}: {candidate['classification']} / "
            f"{candidate['recommended_action']} / score {candidate['total_score']}"
        )
    lines.append("")
    return "\n".join(lines)


def should_sync_sheets(args: argparse.Namespace) -> bool:
    if args.no_sheets:
        return False
    if args.sync_sheets:
        return True
    if os.getenv("MG_HOTSPOT_SPREADSHEET_ID"):
        return True
    return os.getenv("MG_HOTSPOT_SYNC_SHEETS", "").lower() in {"1", "true", "yes"}


def build_sheet_adapter_from_env() -> GoogleSheetsAdapter:
    spreadsheet_id = os.getenv("MG_HOTSPOT_SPREADSHEET_ID")
    if not spreadsheet_id:
        raise RuntimeError("MG_HOTSPOT_SPREADSHEET_ID is required for Sheets sync.")
    return GoogleSheetsAdapter(
        spreadsheet_id=spreadsheet_id,
        credentials_path=os.getenv("MG_HOTSPOT_GOOGLE_CREDENTIALS"),
    )


def run_workflow(
    run_dbt_parse: bool = True,
    artifacts_dir: Path = DEFAULT_ARTIFACTS_DIR,
    sync_sheets: bool = False,
    sheet_adapter: SheetAdapter | None = None,
) -> tuple[dict[str, Any], Path, str | None]:
    prompt_text = PROMPT_PATH.read_text(encoding="utf-8")
    analysis_run_id = f"hotspot_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}_{uuid4().hex[:8]}"
    context = gather_context(run_dbt_parse=run_dbt_parse)
    result = run_analysis(context, prompt_text, analysis_run_id)
    validate_candidate_schema(result["candidate_register"])
    run_dir = write_artifacts(result, artifacts_dir)

    sheet_warning: str | None = None
    if sync_sheets:
        try:
            adapter = sheet_adapter or build_sheet_adapter_from_env()
            sync_to_google_sheets(
                result=result,
                adapter=adapter,
                current_review_tab=os.getenv("MG_HOTSPOT_CURRENT_REVIEW_TAB", "Current Review"),
                analysis_runs_tab=os.getenv("MG_HOTSPOT_ANALYSIS_RUNS_TAB", "Analysis Runs"),
                candidate_history_tab=os.getenv("MG_HOTSPOT_CANDIDATE_HISTORY_TAB", "Candidate History"),
            )
        except Exception as exc:  # noqa: BLE001 - local artifacts still succeed.
            sheet_warning = f"Google Sheets synchronization failed: {exc}"
            result["warnings"].append(sheet_warning)
            (run_dir / "analysis_result.json").write_text(
                stable_json(result) + "\n",
                encoding="utf-8",
            )
    return result, run_dir, sheet_warning


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the manual intermediate-layer hotspot analysis workflow."
    )
    parser.add_argument(
        "--skip-dbt-parse",
        action="store_true",
        help="Do not run dbt parse if target/manifest.json is missing.",
    )
    parser.add_argument(
        "--sync-sheets",
        action="store_true",
        help="Attempt Google Sheets synchronization for this run.",
    )
    parser.add_argument(
        "--no-sheets",
        action="store_true",
        help="Disable Google Sheets synchronization even when the environment enables it.",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=DEFAULT_ARTIFACTS_DIR,
        help="Directory where analysis run artifacts are written.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result, run_dir, sheet_warning = run_workflow(
            run_dbt_parse=not args.skip_dbt_parse,
            artifacts_dir=args.artifacts_dir,
            sync_sheets=should_sync_sheets(args),
        )
    except Exception as exc:  # noqa: BLE001 - CLI should report a clear failure.
        print(f"Hotspot analysis failed: {exc}", file=sys.stderr)
        return 1

    summary = result["summary"]
    print(f"Hotspot analysis run: {result['analysis_run_id']}")
    print(f"Artifacts: {run_dir}")
    print(f"Candidates: {summary['hotspots_identified']}")
    print(
        "Classifications: "
        f"{summary['high_priority_candidates']} high priority, "
        f"{summary['watchlist_candidates']} watchlist, "
        f"{summary['no_action_candidates']} no action"
    )
    if result["missing_context"]:
        print("Missing context:")
        for item in result["missing_context"]:
            print(f"- {item}")
    if sheet_warning:
        print(sheet_warning, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
