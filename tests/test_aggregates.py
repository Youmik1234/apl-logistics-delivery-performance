from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


class AggregateDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fact = pd.read_csv(DATA / "delivery_fact_aggregated.csv.gz")
        cls.countries = pd.read_csv(DATA / "country_summary.csv")
        cls.quality = pd.read_csv(DATA / "data_quality_summary.csv")

    def count(self, status):
        return int(self.fact.loc[
            self.fact["Delivery Status"].eq(status), "Records"
        ].sum())

    def test_total_records_reconcile(self):
        self.assertEqual(int(self.fact["Records"].sum()), 180519)

    def test_cancelled_and_delivery_outcomes_reconcile(self):
        counts = (
            self.count("Shipping canceled"),
            self.count("Late delivery"),
            self.count("Shipping on time"),
            self.count("Advance shipping"),
        )
        self.assertEqual(counts, (7754, 98977, 32196, 41592))
        self.assertEqual(sum(counts), 180519)

    def test_required_modes_are_present(self):
        self.assertEqual(set(self.fact["Shipping Mode"]), {
            "First Class", "Same Day", "Second Class", "Standard Class"
        })

    def test_aggregate_export_has_no_customer_identifiers(self):
        forbidden = {
            "Customer Fname", "Customer Lname", "Customer Street",
            "Customer Id", "Customer Zipcode", "Latitude", "Longitude",
        }
        self.assertTrue(forbidden.isdisjoint(self.fact.columns))
        self.assertEqual(
            set(self.fact.columns),
            {
                "Shipping Mode", "Order Region", "Market", "Customer Segment",
                "Delivery Status", "Delivery Delay Gap", "Records",
            },
        )

    def test_non_cancelled_delay_gap_classes_reconcile_to_status(self):
        eligible = self.fact[self.fact["Delivery Status"].ne("Shipping canceled")]
        positive = int(eligible.loc[eligible["Delivery Delay Gap"] > 0, "Records"].sum())
        zero = int(eligible.loc[eligible["Delivery Delay Gap"] == 0, "Records"].sum())
        negative = int(eligible.loc[eligible["Delivery Delay Gap"] < 0, "Records"].sum())
        self.assertEqual(positive, 98977)
        self.assertEqual(zero, 32196)
        self.assertEqual(negative, 41592)

    def test_country_summary_is_aggregate_only(self):
        self.assertGreaterEqual(len(self.countries), 10)
        self.assertIn("Eligible_Records", self.countries.columns)
        self.assertIn("Late_Rate_Pct", self.countries.columns)
        self.assertFalse(
            {"Customer Fname", "Customer Street", "Customer Id"}.intersection(
                self.countries.columns
            )
        )

    def test_quality_checks_record_no_gap_mismatch(self):
        rows = self.quality.set_index("Check")
        self.assertEqual(int(rows.loc["Non-cancelled gap/status mismatches", "Result"]), 0)
        self.assertEqual(int(rows.loc["Risk flag/status mismatches", "Result"]), 0)


if __name__ == "__main__":
    unittest.main()
