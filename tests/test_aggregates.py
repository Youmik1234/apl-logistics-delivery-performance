from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
sys.path.insert(0, str(ROOT / "src"))
from prepare_aggregates import prepare  # noqa: E402


class PublishedAggregateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fact = pd.read_csv(DATA / "delivery_fact_aggregated.csv.gz")
        cls.countries = pd.read_csv(DATA / "country_summary.csv")
        cls.kpis = pd.read_csv(DATA / "kpi_summary.csv")
        cls.quality = pd.read_csv(DATA / "data_quality_summary.csv")

    def count(self, status):
        return int(self.fact.loc[self.fact["Delivery Status"].eq(status), "Records"].sum())

    def test_total_record_count_reconciles(self):
        self.assertEqual(int(self.fact["Records"].sum()), 180519)

    def test_delivery_outcomes_reconcile(self):
        counts = (
            self.count("Late delivery"),
            self.count("Shipping on time"),
            self.count("Advance shipping"),
            self.count("Shipping canceled"),
        )
        self.assertEqual(counts, (98977, 32196, 41592, 7754))
        self.assertEqual(sum(counts), 180519)

    def test_cancelled_records_are_excluded_from_rates(self):
        eligible = 180519 - self.count("Shipping canceled")
        self.assertEqual(eligible, 172765)
        self.assertAlmostEqual(98977 / eligible * 100, 57.28996035, places=6)
        self.assertAlmostEqual(32196 / eligible * 100, 18.63571904, places=6)
        self.assertAlmostEqual(41592 / eligible * 100, 24.07432061, places=6)
        self.assertAlmostEqual((32196 + 41592) / eligible * 100, 42.71003965, places=6)

    def test_non_cancelled_gap_classes_match_delivery_status(self):
        eligible = self.fact[self.fact["Delivery Status"].ne("Shipping canceled")]
        positive = int(eligible.loc[eligible["Delivery Delay Gap"] > 0, "Records"].sum())
        zero = int(eligible.loc[eligible["Delivery Delay Gap"] == 0, "Records"].sum())
        negative = int(eligible.loc[eligible["Delivery Delay Gap"] < 0, "Records"].sum())
        self.assertEqual((positive, zero, negative), (98977, 32196, 41592))

    def test_published_aggregates_contain_no_direct_identifiers(self):
        forbidden = {
            "Customer Fname", "Customer Lname", "Customer Street", "Customer Id",
            "Order Customer Id", "Customer Zipcode", "Latitude", "Longitude",
        }
        self.assertTrue(forbidden.isdisjoint(self.fact.columns))
        self.assertTrue(forbidden.isdisjoint(self.countries.columns))
        self.assertIn("Eligible_Records", self.countries.columns)
        self.assertIn("Late_Rate_Pct", self.countries.columns)

    def test_country_ranking_excludes_small_categories(self):
        self.assertEqual(
            self.countries.columns.tolist(),
            ["Order Country", "Eligible_Records", "Late_Rate_Pct"],
        )
        self.assertEqual(len(self.countries), 96)
        self.assertTrue(self.countries["Order Country"].is_unique)
        self.assertTrue((self.countries["Eligible_Records"] >= 100).all())
        self.assertTrue(self.countries["Late_Rate_Pct"].between(0, 100).all())

    def test_published_kpis_match_verified_metrics(self):
        values = self.kpis.set_index("KPI")["Value"]
        expected = {
            "Total records": 180519,
            "Cancelled records": 7754,
            "Eligible non-cancelled records": 172765,
            "Late deliveries": 98977,
            "Exactly on-time deliveries": 32196,
            "Early deliveries": 41592,
            "Late-risk flag records": 98977,
            "Late-risk flag share (all records, %)": 54.82913155955883,
            "Late delivery rate (non-cancelled, %)": 57.28996035076549,
            "Exactly on-time rate (non-cancelled, %)": 18.63571904031488,
            "Early rate (non-cancelled, %)": 24.07432060891963,
            "Within-schedule rate (non-cancelled, %)": 42.71003964923451,
            "Average delay among late deliveries (days)": 1.6181840225506936,
            "Average signed gap (non-cancelled, days)": 0.5654964836627789,
            "Median signed gap (non-cancelled, days)": 1.0,
        }
        self.assertEqual(set(expected), set(values.index))
        for name, expected_value in expected.items():
            self.assertAlmostEqual(float(values[name]), expected_value, places=6)

    def test_aggregated_gap_totals_and_risk_counts_reconcile(self):
        self.assertTrue(
            (self.fact["Gap_Sum"] == self.fact["Delivery Delay Gap"] * self.fact["Records"]).all()
        )
        self.assertEqual(int(self.fact["Late_Risk_Records"].sum()), 98977)

    def test_quality_file_records_source_reconciliation(self):
        rows = self.quality.set_index("Check")
        self.assertEqual(int(rows.loc["Non-cancelled gap/status mismatches", "Result"]), 0)
        self.assertEqual(int(rows.loc["Risk flag/status mismatches", "Result"]), 0)
        self.assertEqual(int(rows.loc["Required analytical fields missing", "Result"]), 0)
        self.assertEqual(int(rows.loc["Minimum public fact-cell count", "Result"]), 1)
        self.assertEqual(int(rows.loc["Fact-table cells below 10 records", "Result"]), 421)


class PreparationPipelineTests(unittest.TestCase):
    def fixture(self):
        return pd.DataFrame({
            "Days for shipping (real)": [2, 0, 1, 3],
            "Days for shipment (scheduled)": [1, 0, 2, 1],
            "Delivery Status": [
                "Late delivery", "Shipping on time", "Advance shipping", "Shipping canceled"
            ],
            "Late_delivery_risk": [1, 0, 0, 0],
            "Shipping Mode": ["First Class", "Same Day", "Second Class", "Standard Class"],
            "Order Region": ["North", "South", "East", "West"],
            "Market": ["M1", "M2", "M3", "M4"],
            "Customer Segment": ["Consumer", "Corporate", "Home Office", "Consumer"],
            "Order Country": ["A", "B", "C", "D"],
        })

    def run_fixture(self, frame):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        source = root / "private_source.csv"
        output = root / "processed"
        frame.to_csv(source, index=False, encoding="cp1252")
        result = prepare(source, output)
        return root, output, result

    def test_pipeline_generates_reconciled_outputs_without_copying_raw_data(self):
        root, output, result = self.run_fixture(self.fixture())
        fact = pd.read_csv(output / "delivery_fact_aggregated.csv.gz")
        kpis = pd.read_csv(output / "kpi_summary.csv").set_index("KPI")
        self.assertEqual(result["rows"], 4)
        self.assertEqual(int(fact["Records"].sum()), 4)
        self.assertTrue({"Late_Risk_Records", "Gap_Sum"}.issubset(fact.columns))
        self.assertEqual(int(fact["Late_Risk_Records"].sum()), 1)
        self.assertEqual(int(fact["Gap_Sum"].sum()), 2)
        self.assertAlmostEqual(float(kpis.loc["Late delivery rate (non-cancelled, %)", "Value"]), 100 / 3)
        self.assertTrue((output / "country_summary.csv").exists())
        country = pd.read_csv(output / "country_summary.csv")
        self.assertEqual(
            country.columns.tolist(),
            ["Order Country", "Eligible_Records", "Late_Rate_Pct"],
        )
        self.assertTrue((output / "shipping_mode_summary.csv").exists())
        self.assertTrue((output / "region_summary.csv").exists())
        self.assertTrue((output / "market_summary.csv").exists())
        self.assertTrue((output / "customer_segment_summary.csv").exists())
        self.assertTrue((output / "region_market_summary.csv").exists())
        self.assertFalse((output / "private_source.csv").exists())
        self.assertEqual(result["non_cancelled_rows"], 3)

    def test_pipeline_rejects_risk_flag_not_equal_to_late_status(self):
        data = self.fixture()
        data.loc[0, "Late_delivery_risk"] = 0
        with self.assertRaisesRegex(ValueError, "Late_delivery_risk disagrees"):
            self.run_fixture(data)

    def test_pipeline_rejects_status_and_gap_mismatch(self):
        data = self.fixture()
        data.loc[0, "Delivery Status"] = "Shipping on time"
        data.loc[0, "Late_delivery_risk"] = 0
        with self.assertRaisesRegex(ValueError, "Shipping-day gap disagrees"):
            self.run_fixture(data)

    def test_pipeline_rejects_negative_durations(self):
        data = self.fixture()
        data.loc[0, "Days for shipping (real)"] = -1
        with self.assertRaisesRegex(ValueError, "negative duration"):
            self.run_fixture(data)

    def test_pipeline_rejects_fractional_durations(self):
        data = self.fixture()
        data["Days for shipping (real)"] = data["Days for shipping (real)"].astype("float64")
        data.loc[0, "Days for shipping (real)"] = 1.5
        with self.assertRaisesRegex(ValueError, "whole days"):
            self.run_fixture(data)

    def test_pipeline_rejects_non_binary_risk(self):
        data = self.fixture()
        data.loc[0, "Late_delivery_risk"] = 2
        with self.assertRaisesRegex(ValueError, "must be binary"):
            self.run_fixture(data)

    def test_pipeline_rejects_unknown_status(self):
        data = self.fixture()
        data.loc[0, "Delivery Status"] = "Delayed maybe"
        with self.assertRaisesRegex(ValueError, "Unexpected Delivery Status"):
            self.run_fixture(data)


if __name__ == "__main__":
    unittest.main()
