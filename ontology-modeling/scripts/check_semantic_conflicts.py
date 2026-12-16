#!/usr/bin/env python3
"""Compare ontology bindings with a live semantic snapshot and optional physical columns."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}


def default_paths() -> tuple[Path, Path, Path | None]:
    root = Path(os.environ.get("YQN_ONTOLOGY_ROOT", r"D:\AI数据中台架构"))
    semantic = root / "work" / "ontology-semantic-conflict-20261216" / "semantic_refresh_20261216.json"
    physical = root / "work" / "adb-verify-20261214" / "columns.csv"
    return (
        root / "yqn_onto.ttl",
        root / "work" / "ontology-mvp" / "ontology_bindings.json",
        semantic if semantic.exists() else None,
        physical if physical.exists() else None,
    )


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_physical_columns(path: Path) -> tuple[dict[str, set[str]], dict[tuple[str, str], str]]:
    tables: dict[str, set[str]] = defaultdict(set)
    types: dict[tuple[str, str], str] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            table = (row.get("table_name") or "").casefold()
            column = (row.get("column_name") or "").casefold()
            if not table or not column:
                continue
            tables[table].add(column)
            types[(table, column)] = row.get("column_type") or row.get("data_type") or ""
    return dict(tables), types


def norm_type(value: str) -> str:
    return re.sub(r"\s+", "", (value or "").casefold())


def norm_name(value: str) -> str:
    return (value or "").strip().casefold()


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    text = str(value)
    match = re.search(r"(\d{4})-?(\d{2})-?(\d{2})", text)
    if not match:
        return None
    return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"


def redact_text(text: object, table_terms: set[str] | None = None, field_terms: set[str] | None = None) -> str:
    value = str(text or "")
    for term in sorted(table_terms or set(), key=len, reverse=True):
        if term:
            value = value.replace(term, "<table>")
    for term in sorted(field_terms or set(), key=len, reverse=True):
        if term:
            value = value.replace(term, "<field>")
    value = re.sub(r"jdbc:[^\s]+", "<jdbc-url>", value, flags=re.IGNORECASE)
    value = re.sub(r"(?i)(password|passwd|token|secret|access_key|secret_key)\s*[=:]\s*\S+", r"\1=<redacted>", value)
    return value


def collect_redaction_terms(bindings: dict, snapshot: dict) -> tuple[set[str], set[str]]:
    tables: set[str] = set()
    fields: set[str] = set()
    for _, spec, _ in iter_bindings(bindings):
        table = str(spec.get("table") or "")
        if table:
            tables.add(table)
        for item in binding_fields(spec):
            name = field_name(item)
            if name:
                fields.add(name)
    for item in snapshot.get("l4_query_dataset") or []:
        table = str(item.get("physical_table") or "")
        if table:
            tables.add(table)
    for item in snapshot.get("l4_dataset_fields") or []:
        name = str(item.get("field_name") or "")
        if name:
            fields.add(name)
    return tables, fields


def finding(severity: str, code: str, location: str, message: str, evidence: str = "") -> dict:
    return {
        "severity": severity,
        "code": code,
        "location": location,
        "message": message,
        "evidence": evidence,
    }


def iter_bindings(bindings: dict):
    for name, spec in (bindings.get("datasets") or {}).items():
        if isinstance(spec, dict):
            yield name, spec, "datasets"
    for name, spec in (bindings.get("record_mappings") or {}).items():
        if isinstance(spec, dict):
            yield name, spec, "record_mappings"


def binding_fields(spec: dict) -> list[dict]:
    fields: list[dict] = []
    for key in ("fields", "source_field_mappings"):
        for item in spec.get(key) or []:
            if isinstance(item, dict):
                fields.append(item)
    return fields


def field_name(item: dict) -> str:
    return str(item.get("physical_field") or item.get("field") or "").strip()


def metric_code(item: dict) -> str:
    return str(item.get("metric_code") or "").strip()


def metric_map_code(item: dict) -> str:
    return str(item.get("metric_map_code") or "").strip()


def build_semantic_index(snapshot: dict):
    datasets = {str(x.get("dataset_code")): x for x in snapshot.get("l4_query_dataset") or []}
    fields: dict[str, dict[str, dict]] = defaultdict(dict)
    for item in snapshot.get("l4_dataset_fields") or []:
        ds = str(item.get("dataset_code") or "")
        name = str(item.get("field_name") or "")
        if ds and name:
            fields[ds][name] = item
    metric_maps: dict[str, dict[str, dict]] = defaultdict(dict)
    for item in snapshot.get("l3_metric_map") or []:
        ds = str(item.get("dataset_code") or "")
        code = str(item.get("metric_code") or "")
        if ds and code:
            metric_maps[ds][code] = item
    metric_defs = {str(x.get("metric_code")): x for x in snapshot.get("l3_metric_def") or []}
    return datasets, fields, metric_maps, metric_defs


def grain_findings(dataset: str, coarse: str, detailed: str) -> list[dict]:
    text = detailed or ""
    findings: list[dict] = []
    compact = text.replace("\n", "").replace(" ", "")

    singlerow_markers = ("同一订单不应产生多行", "一订单一行", "一行代表一个订单", "同一订单不产生多行")
    multirow_markers = ("同一订单可", "多个柜型", "多行", "不同柜型", "附加维度")
    singlerow_ok_markers = ("同一订单不应产生多行", "一订单一行", "一行代表一个订单", "同一订单不产生多行")

    if coarse == "order_detail_singlerow" and (
        any(m in compact for m in singlerow_ok_markers)
        or re.search(r"一行代表[^。；;]*订单", compact)
    ):
        return []
    if coarse == "order_detail_singlerow" and any(m in compact for m in multirow_markers):
        findings.append(finding("P1", "GRAIN_CONFLICT", f"record_mappings.{dataset}", "绑定登记为单行，但线上 grain 含多行或附加维度线索", detailed[:240]))
    if coarse == "order_detail_multirow" and any(m in compact for m in singlerow_markers) and "不代表" not in compact:
        findings.append(finding("P1", "GRAIN_CONFLICT", f"record_mappings.{dataset}", "绑定登记为多行，但线上 grain 声明一订单一行", detailed[:240]))
    if coarse == "monthly_aggregate" and "日" in compact and "月" not in compact:
        findings.append(finding("P2", "GRAIN_HINT", f"record_mappings.{dataset}", "绑定登记为月度汇总，但线上 grain 未见月度线索", detailed[:240]))
    if coarse == "daily_aggregate" and "月" in compact and "日" not in compact:
        findings.append(finding("P2", "GRAIN_HINT", f"record_mappings.{dataset}", "绑定登记为日汇总，但线上 grain 更接近月度", detailed[:240]))
    return findings


def check_semantic(
    bindings: dict,
    snapshot: dict,
    physical_columns: tuple[dict[str, set[str]], dict[tuple[str, str], str]] | None = None,
    physical_snapshot_date: str | None = None,
):
    datasets, semantic_fields, semantic_metrics, _ = build_semantic_index(snapshot)
    findings: list[dict] = []
    bound_names: set[str] = set()
    bound_fields: dict[str, set[str]] = defaultdict(set)
    bound_metrics: dict[str, set[str]] = defaultdict(set)

    for name, spec, kind in iter_bindings(bindings):
        bound_names.add(name)
        if name not in datasets:
            findings.append(finding("P1", "BINDING_DATASET_NOT_IN_SEMANTIC", f"{kind}.{name}", "绑定数据集在线上语义快照中不存在"))
            continue

        sem = datasets[name]
        table = str(spec.get("table") or sem.get("physical_table") or "")
        sem_table = str(sem.get("physical_table") or "")
        if table and sem_table and norm_name(table) != norm_name(sem_table):
            findings.append(finding("P1", "PHYSICAL_TABLE_MISMATCH", f"{kind}.{name}.table", f"绑定表名 {table} 与线上语义 {sem_table} 不一致"))

        coarse = str(spec.get("record_grain_type") or "")
        if not coarse:
            findings.append(finding("P1", "GRAIN_MISSING", f"{kind}.{name}", "绑定缺少 record_grain_type"))
        else:
            findings.extend(grain_findings(name, coarse, str(sem.get("grain") or "")))

        for item in binding_fields(spec):
            fname = field_name(item)
            if not fname:
                continue
            bound_fields[name].add(fname)
            sem_field = semantic_fields.get(name, {}).get(fname)
            if sem_field is None:
                findings.append(finding("P1", "FIELD_NOT_IN_SEMANTIC", f"{kind}.{name}.{fname}", "绑定字段在线上语义快照中不存在"))
                continue
            physical_type = norm_type(str(item.get("physical_type") or ""))
            semantic_type = norm_type(str(sem_field.get("data_type") or ""))
            if physical_type and semantic_type and physical_type != semantic_type:
                findings.append(finding("P2", "FIELD_TYPE_DIFF", f"{kind}.{name}.{fname}", f"绑定类型 {item.get('physical_type')} 与线上语义 {sem_field.get('data_type')} 不一致"))

        for item in spec.get("metric_mappings") or []:
            code = metric_code(item)
            if not code:
                continue
            bound_metrics[name].add(code)
            if code not in semantic_metrics.get(name, {}):
                findings.append(finding("P1", "METRIC_NOT_IN_SEMANTIC", f"{kind}.{name}.{code}", "绑定指标在线上语义快照中不存在"))
            map_code = metric_map_code(item)
            sem_map = semantic_metrics.get(name, {}).get(code)
            if map_code and sem_map and sem_map.get("metric_map_code") and map_code != sem_map["metric_map_code"]:
                findings.append(finding("P1", "METRIC_MAP_MISMATCH", f"{kind}.{name}.{code}", f"绑定 metric_map_code {map_code} 与线上 {sem_map['metric_map_code']} 不一致"))

    for ds in sorted(set(datasets) - bound_names):
        findings.append(finding("P2", "DATASET_NOT_BOUND", ds, "线上语义数据集未进入本地绑定"))

    for ds in sorted(set(datasets) & bound_names):
        missing_fields = sorted(set(semantic_fields.get(ds, {})) - bound_fields.get(ds, set()))
        if missing_fields:
            findings.append(finding("P2", "FIELDS_NOT_BOUND", ds, f"线上字段未绑定 {len(missing_fields)} 个", ", ".join(missing_fields[:12])))
        missing_metrics = sorted(set(semantic_metrics.get(ds, {})) - bound_metrics.get(ds, set()))
        if missing_metrics:
            findings.append(finding("P2", "METRICS_NOT_REFERENCED", ds, f"线上指标未被本地引用 {len(missing_metrics)} 个", ", ".join(missing_metrics[:12])))

    if physical_columns:
        physical_tables, physical_types = physical_columns
        for name, spec, kind in iter_bindings(bindings):
            table = str(spec.get("table") or (datasets.get(name) or {}).get("physical_table") or "")
            if not table:
                continue
            binding_date = parse_date(str(spec.get("verified_at") or spec.get("record_grain_verified_at") or ""))
            stale = bool(physical_snapshot_date and binding_date and binding_date > physical_snapshot_date)
            key = table.casefold()
            if key not in physical_tables:
                if stale:
                    findings.append(finding("P2", "PHYSICAL_SNAPSHOT_STALE", f"{kind}.{name}", f"物理快照 {physical_snapshot_date} 早于绑定核对 {binding_date}，表缺失需刷新快照后复核", table))
                else:
                    findings.append(finding("P1", "PHYSICAL_TABLE_MISSING", f"{kind}.{name}", f"物理库中未找到表 {table}"))
                continue
            for item in binding_fields(spec):
                fname = field_name(item)
                if not fname:
                    continue
                if fname.casefold() not in physical_tables[key]:
                    if stale:
                        findings.append(finding("P2", "PHYSICAL_SNAPSHOT_STALE", f"{kind}.{name}.{fname}", f"物理快照 {physical_snapshot_date} 早于绑定核对 {binding_date}，字段缺失需刷新快照后复核", table))
                    else:
                        findings.append(finding("P1", "PHYSICAL_COLUMN_MISSING", f"{kind}.{name}.{fname}", f"物理表 {table} 中未找到字段"))
                physical_type = norm_type(str(item.get("physical_type") or ""))
                actual_type = norm_type(physical_types.get((key, fname.casefold()), ""))
                if physical_type and actual_type and physical_type != actual_type:
                    if stale:
                        findings.append(finding("P2", "PHYSICAL_SNAPSHOT_STALE", f"{kind}.{name}.{fname}", f"物理快照 {physical_snapshot_date} 早于绑定核对 {binding_date}，类型差异需刷新快照后复核", f"{item.get('physical_type')} vs {actual_type}"))
                    else:
                        findings.append(finding("P2", "PHYSICAL_TYPE_DIFF", f"{kind}.{name}.{fname}", f"绑定类型 {item.get('physical_type')} 与物理列 {actual_type} 不一致"))

    findings.sort(key=lambda x: (SEVERITY_ORDER.get(x["severity"], 9), x["code"], x["location"]))
    unique: list[dict] = []
    seen: set[tuple[str, str, str, str]] = set()
    for item in findings:
        key = (item["severity"], item["code"], item["location"], item["message"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def render_markdown(
    inputs: dict,
    findings: list[dict],
    snapshot: dict,
    table_terms: set[str] | None = None,
    field_terms: set[str] | None = None,
) -> str:
    counts = Counter(x["severity"] for x in findings)
    lines = [
        "# 本体、绑定与线上语义冲突核验",
        "",
        "## 输入",
        "",
        f"- TTL：`{inputs['ttl']}`",
        f"- 绑定：`{inputs['bindings']}`",
        f"- 线上语义快照：`{inputs['semantic']}`",
        f"- 物理字段快照：`{inputs.get('physical') or '未提供'}`",
        f"- 物理快照日期：`{inputs.get('physical_snapshot_date') or '未提供'}`",
        f"- 快照数据集：{len(snapshot.get('l4_query_dataset') or [])}",
        f"- 快照 L4 字段：{len(snapshot.get('l4_dataset_fields') or [])}",
        f"- 快照 L3 指标映射：{len(snapshot.get('l3_metric_map') or [])}",
        "",
        "## 摘要",
        "",
        "| 级别 | 数量 |",
        "|---|---|",
    ]
    for severity in ("P0", "P1", "P2", "INFO"):
        lines.append(f"| {severity} | {counts.get(severity, 0)} |")
    lines.extend(["", "## findings", ""])
    if not findings:
        lines.append("未发现可机械判定的冲突。")
    for item in findings:
        location = redact_text(item["location"], table_terms, field_terms)
        message = redact_text(item["message"], table_terms, field_terms)
        lines.append(f"- **{item['severity']} {item['code']}** `{location}`：{message}")
        if item.get("evidence"):
            lines.append(f"  - 证据：{redact_text(item['evidence'], table_terms, field_terms)}")
    lines.extend(["", "## 边界", "", "- 粒度检查是对线上 grain 文本的提示性判断，不替代人工确认。", "- 物理字段检查依赖传入的物理快照；快照过期时，缺失字段可能只是快照未刷新。", "- P2 为覆盖或类型提示，默认不作为失败；可用 `--strict` 让 P2 也返回非零。", "- 线上语义自身冲突、业务规则守恒和数据样本唯一性仍需另行核验。"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    default_ttl, default_bindings, default_semantic, default_physical = default_paths()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ttl", type=Path, default=default_ttl)
    parser.add_argument("--bindings", type=Path, default=default_bindings)
    parser.add_argument("--semantic", type=Path, default=default_semantic)
    parser.add_argument("--physical-columns", type=Path, default=default_physical)
    parser.add_argument("--physical-snapshot-date", help="物理快照日期，如 2026-12-14；默认从路径推断")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="P2 也返回非零")
    parser.add_argument("--redact-db", action="store_true", help="脱敏物理表名、物理字段名、连接串和凭证")
    args = parser.parse_args(argv)

    if args.semantic is None:
        print("ERROR: 未提供 --semantic，且默认快照不存在", file=sys.stderr)
        return 1
    try:
        bindings = load_json(args.bindings)
        snapshot = load_json(args.semantic)
        physical = load_physical_columns(args.physical_columns) if args.physical_columns and args.physical_columns.exists() else None
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    physical_snapshot_date = parse_date(args.physical_snapshot_date or str(args.physical_columns or ""))
    findings = check_semantic(bindings, snapshot, physical, physical_snapshot_date)
    inputs = {
        "ttl": str(args.ttl),
        "bindings": str(args.bindings),
        "semantic": str(args.semantic),
        "physical": str(args.physical_columns) if args.physical_columns else None,
        "physical_snapshot_date": physical_snapshot_date,
    }
    table_terms, field_terms = collect_redaction_terms(bindings, snapshot) if args.redact_db else (set(), set())
    report = render_markdown(inputs, findings, snapshot, table_terms, field_terms)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    if args.json:
        print(json.dumps({"inputs": inputs, "findings": findings}, ensure_ascii=False, indent=2))
    else:
        print(report, end="")

    has_p01 = any(x["severity"] in ("P0", "P1") for x in findings)
    has_p2 = any(x["severity"] == "P2" for x in findings)
    return 1 if has_p01 or (args.strict and has_p2) else 0


if __name__ == "__main__":
    raise SystemExit(main())
