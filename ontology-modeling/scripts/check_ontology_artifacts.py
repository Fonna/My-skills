#!/usr/bin/env python3
"""Check YQN ontology and binding artifacts for mechanically verifiable rules."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from rdflib import Graph, RDF, RDFS, OWL, Namespace


ALLOWED_GRAIN_TYPES = {
    "order_detail_singlerow",
    "order_detail_multirow",
    "order_detail_pending_verification",
    "monthly_aggregate",
    "daily_aggregate",
    "route_cost_record",
    "result_record",
    "task_detail",
}

REQUIRED_ANNOTATIONS = {
    "semanticLayer",
    "exposureStatus",
    "semanticMappingType",
    "recordGrainType",
    "grainAuthority",
}

CLASS_KEYS = ("fact_class", "record_class", "source_record_class")
FIELD_CLASS_KEYS = ("target_class",)
FIELD_PROPERTY_KEYS = ("value_property", "reference_relation")


def default_paths() -> tuple[Path, Path]:
    root = Path(os.environ.get("YQN_ONTOLOGY_ROOT", r"D:\AI数据中台架构"))
    return root / "yqn_onto.ttl", root / "work" / "ontology-mvp" / "ontology_bindings.json"


def local_name(value: object) -> str:
    text = str(value)
    return text.rsplit("#", 1)[-1].rsplit("/", 1)[-1]


def load_graph(path: Path) -> Graph:
    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def load_bindings(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def collect_terms(graph: Graph, ns: Namespace) -> tuple[set[str], set[str], set[str]]:
    classes = {local_name(s) for s in graph.subjects(RDF.type, OWL.Class) if str(s).startswith(str(ns))}
    properties = {
        local_name(s)
        for s in graph.subjects(RDF.type, None)
        if str(s).startswith(str(ns))
        and any(graph.value(s, RDF.type) == t for t in (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty))
    }
    annotations = {local_name(s) for s in graph.subjects(RDF.type, OWL.AnnotationProperty) if str(s).startswith(str(ns))}
    return classes, properties, annotations


def iter_mappings(bindings: dict):
    for name, spec in (bindings.get("datasets") or {}).items():
        if isinstance(spec, dict):
            yield f"datasets.{name}", spec
    for name, spec in (bindings.get("record_mappings") or {}).items():
        if isinstance(spec, dict):
            yield f"record_mappings.{name}", spec


def check_date(value: object) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))


def check_bindings(graph: Graph, bindings: dict, ns: Namespace) -> tuple[list[str], list[str], set[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    bound_classes: set[str] = set()
    classes, properties, annotations = collect_terms(graph, ns)

    ontology = next(graph.subjects(RDF.type, OWL.Ontology), None)
    version = graph.value(ontology, OWL.versionInfo) if ontology is not None else None
    if version is None:
        errors.append("TTL 缺少 owl:versionInfo")

    for annotation in sorted(REQUIRED_ANNOTATIONS - annotations):
        warnings.append(f"TTL 缺少建议注解属性 yqn:{annotation}")

    for location, spec in iter_mappings(bindings):
        for key in CLASS_KEYS:
            value = spec.get(key)
            if not value:
                continue
            bound_classes.add(str(value))
            if str(value) not in classes:
                errors.append(f"{location}.{key} 指向不存在的类: {value}")

        grain = spec.get("record_grain_type")
        if not grain:
            errors.append(f"{location} 缺少 record_grain_type")
        elif grain not in ALLOWED_GRAIN_TYPES:
            errors.append(f"{location}.record_grain_type 非法: {grain}")

        authority = str(spec.get("record_grain_authority", ""))
        if "l4_query_dataset.grain" not in authority and "线上语义" not in authority:
            errors.append(f"{location}.record_grain_authority 未指向线上语义 grain")

        verified_at = spec.get("record_grain_verified_at")
        if not check_date(verified_at):
            errors.append(f"{location}.record_grain_verified_at 不是 YYYY-MM-DD: {verified_at!r}")

        for field in spec.get("fields") or spec.get("source_field_mappings") or []:
            if not isinstance(field, dict):
                continue
            for key in FIELD_CLASS_KEYS:
                value = field.get(key)
                if value and str(value) not in classes:
                    warnings.append(f"{location}.fields.{key} 指向未登记类: {value}")
            for key in FIELD_PROPERTY_KEYS:
                value = field.get(key)
                if value and str(value) not in properties and str(value) not in annotations:
                    warnings.append(f"{location}.fields.{key} 指向未登记属性: {value}")
            source_class = field.get("source_record_class")
            if source_class and str(source_class) not in classes:
                errors.append(f"{location}.fields.source_record_class 指向不存在的类: {source_class}")

    for name in sorted(bound_classes & classes):
        node = ns[name]
        if graph.value(node, RDFS.label) is None:
            warnings.append(f"绑定类缺少 rdfs:label: {name}")
        if graph.value(node, RDFS.comment) is None:
            warnings.append(f"绑定类缺少 rdfs:comment: {name}")

    return errors, warnings, bound_classes


def main(argv: list[str] | None = None) -> int:
    default_ttl, default_bindings = default_paths()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ttl", type=Path, default=default_ttl)
    parser.add_argument("--bindings", type=Path, default=default_bindings)
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    try:
        graph = load_graph(args.ttl)
        bindings = load_bindings(args.bindings)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    ns = Namespace(bindings.get("namespace") or "https://ontology.yqn.com/order#")
    errors, warnings, bound_classes = check_bindings(graph, bindings, ns)
    result = {
        "ttl": str(args.ttl),
        "bindings": str(args.bindings),
        "classes": len({local_name(s) for s in graph.subjects(RDF.type, OWL.Class)}),
        "bound_classes": len(bound_classes),
        "errors": errors,
        "warnings": warnings,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"TTL: {result['ttl']}")
        print(f"Bindings: {result['bindings']}")
        print(f"Classes: {result['classes']}, bound classes: {result['bound_classes']}")
        for warning in warnings:
            print(f"WARN: {warning}")
        for error in errors:
            print(f"ERROR: {error}")
        if not errors:
            print("OK: mechanically checkable rules passed")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
