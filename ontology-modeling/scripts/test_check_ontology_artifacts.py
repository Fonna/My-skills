import unittest
from pathlib import Path

from rdflib import Graph, Namespace

import check_ontology_artifacts as checker


TTL = """
@prefix yqn: <https://ontology.yqn.com/order#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<https://ontology.yqn.com/order> a owl:Ontology ;
    owl:versionInfo "test" .

yqn:semanticLayer a owl:AnnotationProperty .
yqn:exposureStatus a owl:AnnotationProperty .
yqn:semanticMappingType a owl:AnnotationProperty .
yqn:recordGrainType a owl:AnnotationProperty .
yqn:grainAuthority a owl:AnnotationProperty .

yqn:AnalysisRecord a owl:Class ;
    rdfs:label "记录" ;
    rdfs:comment "来源记录" .

yqn:FactClass a owl:Class ;
    rdfs:label "事实" ;
    rdfs:comment "事实类" .

yqn:ExampleRecord a owl:Class ;
    rdfs:subClassOf yqn:AnalysisRecord ;
    rdfs:label "示例记录" ;
    rdfs:comment "示例" ;
    yqn:recordGrainType "order_detail_multirow" ;
    yqn:grainAuthority "线上语义层 l4_query_dataset.grain" .

yqn:targetClass a owl:ObjectProperty .
yqn:valueProperty a owl:DatatypeProperty .
"""


def graph() -> Graph:
    g = Graph()
    g.parse(data=TTL, format="turtle")
    return g


def bindings(**overrides) -> dict:
    spec = {
        "fact_class": "FactClass",
        "record_class": "ExampleRecord",
        "source_record_class": "ExampleRecord",
        "record_grain_type": "order_detail_multirow",
        "record_grain_authority": "线上语义层 l4_query_dataset.grain",
        "record_grain_verified_at": "2026-12-16",
        "fields": [],
    }
    spec.update(overrides)
    return {"namespace": "https://ontology.yqn.com/order#", "datasets": {"example": spec}}


class CheckerTests(unittest.TestCase):
    def test_valid_binding_passes(self):
        errors, warnings, _ = checker.check_bindings(
            graph(), bindings(), Namespace("https://ontology.yqn.com/order#")
        )
        self.assertEqual(errors, [])

    def test_missing_class_is_error(self):
        errors, _, _ = checker.check_bindings(
            graph(), bindings(source_record_class="MissingRecord"), Namespace("https://ontology.yqn.com/order#")
        )
        self.assertTrue(any("MissingRecord" in e for e in errors))

    def test_bad_grain_is_error(self):
        errors, _, _ = checker.check_bindings(
            graph(), bindings(record_grain_type="bad_grain"), Namespace("https://ontology.yqn.com/order#")
        )
        self.assertTrue(any("bad_grain" in e for e in errors))

    def test_missing_authority_is_error(self):
        errors, _, _ = checker.check_bindings(
            graph(), bindings(record_grain_authority="unknown"), Namespace("https://ontology.yqn.com/order#")
        )
        self.assertTrue(any("record_grain_authority" in e for e in errors))

    def test_field_reference_warns_not_errors(self):
        spec = bindings(fields=[{"target_class": "MissingFact", "value_property": "missingProperty"}])
        errors, warnings, _ = checker.check_bindings(
            graph(), spec, Namespace("https://ontology.yqn.com/order#")
        )
        self.assertEqual(errors, [])
        self.assertTrue(any("MissingFact" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
