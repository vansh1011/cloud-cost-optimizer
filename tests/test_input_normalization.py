import unittest

from processing.input_normalization import (
    get_header_mapping,
    resolve_dataset_path,
    validate_headers,
)


class InputNormalizationTests(unittest.TestCase):
    def test_aws_cur_headers_are_recognized(self):
        headers = [
            "line_item_usage_start_date",
            "line_item_resource_id",
            "line_item_product_code",
            "line_item_usage_type",
            "line_item_usage_amount",
            "line_item_unblended_cost",
        ]
        self.assertEqual(validate_headers("cur", headers), [])
        mapping = get_header_mapping("cur", headers)
        self.assertEqual(mapping["line_item_unblended_cost"], "cost")
        self.assertEqual(mapping["line_item_resource_id"], "resource_id")

    def test_telemetry_aliases_are_recognized(self):
        headers = [
            "@timestamp", "host", "cpu_usage_percent",
            "memory_usage_percent", "avg_latency_ms", "error_count",
        ]
        self.assertEqual(validate_headers("telemetry", headers), [])

    def test_ai_usage_aliases_are_recognized(self):
        headers = [
            "created_at", "application_name", "model_name",
            "prompt_tokens", "completion_tokens", "duration_ms",
            "retries", "task_type",
        ]
        self.assertEqual(validate_headers("ai_usage", headers), [])

    def test_missing_columns_are_reported(self):
        missing = validate_headers("cur", ["line_item_resource_id", "cost"])
        self.assertIn("usage_date", missing)
        self.assertIn("service", missing)

    def test_equivalent_duplicate_columns_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous columns"):
            get_header_mapping("cur", ["cost", "line_item_unblended_cost"])

    def test_sample_files_are_used_when_no_upload_exists(self):
        self.assertEqual(resolve_dataset_path("cur").name, "cur_data.csv")
        self.assertEqual(resolve_dataset_path("telemetry").name, "telemetry.csv")
        self.assertEqual(resolve_dataset_path("ai_usage").name, "ai_usage.csv")


if __name__ == "__main__":
    unittest.main()
