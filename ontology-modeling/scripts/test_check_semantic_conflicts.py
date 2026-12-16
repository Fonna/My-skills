import unittest

import check_semantic_conflicts as checker


def snapshot(grain: str = "一行代表一个订单") -> dict:
    return {
        "l4_query_dataset": [
            {"dataset_code": "ds", "physical_table": "tbl", "grain": grain}
        ],
        "l4_dataset_fields": [
            {"dataset_code": "ds", "field_name": "订单id", "data_type": "bigint"}
        ],
        "l3_metric_map": [
            {"dataset_code": "ds", "metric_code": "m1", "metric_map_code": "map1"}
        ],
        "l3_metric_def": [{"metric_code": "m1"}],
    }


def bindings(field: str = "订单id", grain: str = "order_detail_singlerow") -> dict:
    return {
        "record_mappings": {
            "ds": {
                "table": "tbl",
                "record_grain_type": grain,
                "source_record_class": "ExampleRecord",
                "fields": [{"field": field, "physical_type": "bigint"}],
                "metric_mappings": [{"metric_code": "m1", "metric_map_code": "map1"}],
            }
        }
    }


class SemanticConflictTests(unittest.TestCase):
    def test_valid_binding_passes(self):
        findings = checker.check_semantic(bindings(), snapshot())
        self.assertEqual(findings, [])

    def test_missing_field_is_p1(self):
        findings = checker.check_semantic(bindings(field="不存在字段"), snapshot())
        self.assertTrue(any(x["code"] == "FIELD_NOT_IN_SEMANTIC" and x["severity"] == "P1" for x in findings))

    def test_grain_conflict_is_p1(self):
        findings = checker.check_semantic(
            bindings(grain="order_detail_multirow"),
            snapshot(grain="同一订单不应产生多行"),
        )
        self.assertTrue(any(x["code"] == "GRAIN_CONFLICT" and x["severity"] == "P1" for x in findings))

    def test_redaction_removes_db_terms_and_secrets(self):
        text = "jdbc:mysql://host/db password=abc tbl 订单id"
        redacted = checker.redact_text(text, {"tbl"}, {"订单id"})
        self.assertNotIn("jdbc:mysql", redacted)
        self.assertNotIn("abc", redacted)
        self.assertNotIn("tbl", redacted)
        self.assertNotIn("订单id", redacted)


if __name__ == "__main__":
    unittest.main()
