import unittest

from analytics.infrastructure_rules import (
    apply_infrastructure_rules,
)


class InfrastructureRulesTests(unittest.TestCase):

    def setUp(self):

        self.base_resource = {
            "resource_id": "i-test-1",
            "service": "EC2",
            "total_cost": 500.0,
            "currency": "USD",
            "avg_cpu": 12.0,
            "avg_memory": 25.0,
            "avg_latency": 120.0,
            "total_errors": 2.0,
            "p95_cpu": 20.0,
            "p95_memory": 30.0,
            "instance_type": "m5.xlarge",
            "hourly_price_usd": 0.192,
        }

    def test_r1_detects_strong_underutilization(self):

        results = apply_infrastructure_rules([self.base_resource])

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["rule_id"],
            "INFRA-R1",
        )

    def test_r2_detects_moderate_headroom(self):

        resource = {
            **self.base_resource,
            "avg_cpu": 42.0,
            "avg_memory": 55.0,
            "p95_cpu": 20.0,
            "p95_memory": 80.0,
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["rule_id"],
            "INFRA-R2",
        )

    def test_r1_prevents_duplicate_r2(self):

        results = apply_infrastructure_rules([self.base_resource])

        self.assertEqual(len(results), 1)

    def test_high_latency_blocks_capacity_reduction(self):

        resource = {
            **self.base_resource,
            "avg_latency": 450.0,
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(results, [])

    def test_high_errors_blocks_capacity_reduction(self):

        resource = {
            **self.base_resource,
            "total_errors": 20.0,
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(results, [])

    def test_missing_performance_telemetry_blocks_reduction(self):

        resource = {
            **self.base_resource,
            "avg_latency": None,
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(results, [])

    def test_non_ec2_resources_are_ignored(self):

        resource = {
            **self.base_resource,
            "service": "RDS",
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(results, [])

    def test_zero_cost_resources_are_ignored(self):

        resource = {
            **self.base_resource,
            "total_cost": 0.0,
        }

        results = apply_infrastructure_rules([resource])

        self.assertEqual(results, [])

    def test_missing_required_column_raises_error(self):

        resource = dict(self.base_resource)
        del resource["avg_cpu"]

        with self.assertRaisesRegex(
            ValueError,
            "avg_cpu",
        ):
            apply_infrastructure_rules([resource])


if __name__ == "__main__":
    unittest.main()
