"""Build validated aggregate outputs from a private APL Logistics CSV.

Usage:
    python src/prepare_aggregates.py /path/to/APL_Logistics.csv

The source file is read locally and is never copied into the output directory.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = {
    "Days for shipping (real)", "Days for shipment (scheduled)",
    "Delivery Status", "Late_delivery_risk", "Shipping Mode",
    "Order Region", "Market", "Customer Segment", "Order Country",
}
STATUSES = {
    "Late delivery", "Shipping on time", "Advance shipping", "Shipping canceled",
}
CANCELLED = "Shipping canceled"
LATE = "Late delivery"
ON_TIME = "Shipping on time"
EARLY = "Advance shipping"


def validate_source(data: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Validate every field used for KPIs and derive the signed shipping-day gap."""
    source_columns = len(data.columns)
    missing_columns = REQUIRED.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    required = sorted(REQUIRED)
    missing_values = data[required].isna().sum()
    missing_values = missing_values[missing_values > 0]
    if not missing_values.empty:
        raise ValueError(f"Required analytical fields contain missing values: {missing_values.to_dict()}")

    for column in ("Days for shipping (real)", "Days for shipment (scheduled)", "Late_delivery_risk"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
        if not np.isfinite(data[column].to_numpy(dtype="float64")).all():
            raise ValueError(f"{column} contains non-numeric or non-finite values.")

    for column in ("Days for shipping (real)", "Days for shipment (scheduled)"):
        values = data[column]
        if (values < 0).any():
            raise ValueError(f"{column} contains negative duration values.")
        if not np.equal(values, np.floor(values)).all():
            raise ValueError(f"{column} must contain whole days.")

    risk_values = set(data["Late_delivery_risk"].unique().tolist())
    if not risk_values.issubset({0, 1}):
        raise ValueError(f"Late_delivery_risk must be binary (0 or 1); found {sorted(risk_values)}.")

    statuses = set(data["Delivery Status"].unique().tolist())
    unknown = statuses.difference(STATUSES)
    if unknown:
        raise ValueError(f"Unexpected Delivery Status values: {sorted(unknown)}")

    data["Delivery Delay Gap"] = (
        data["Days for shipping (real)"] - data["Days for shipment (scheduled)"]
    ).astype("int64")

    status = data["Delivery Status"]
    gap = data["Delivery Delay Gap"]
    eligible = status.ne(CANCELLED)
    expected = pd.Series(index=data.index, dtype="object")
    expected.loc[gap > 0] = LATE
    expected.loc[gap == 0] = ON_TIME
    expected.loc[gap < 0] = EARLY
    gap_mismatches = int((eligible & status.ne(expected)).sum())
    if gap_mismatches:
        raise ValueError(
            f"Shipping-day gap disagrees with Delivery Status for {gap_mismatches:,} "
            "non-cancelled records."
        )

    expected_risk = status.eq(LATE).astype("int8")
    risk_mismatches = int(data["Late_delivery_risk"].ne(expected_risk).sum())
    if risk_mismatches:
        raise ValueError(
            f"Late_delivery_risk disagrees with Late delivery status for {risk_mismatches:,} records. "
            "Do not use this field as a validated prediction target."
        )

    return data, source_columns


def group_summary(data: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    """Return weighted counts and metrics for one or more categorical dimensions."""
    status = data["Delivery Status"]
    work = data.assign(
        Eligible=status.ne(CANCELLED).astype("int64"),
        Cancelled=status.eq(CANCELLED).astype("int64"),
        Late=status.eq(LATE).astype("int64"),
        On_Time=status.eq(ON_TIME).astype("int64"),
        Early=status.eq(EARLY).astype("int64"),
        Late_Risk=data["Late_delivery_risk"].astype("int64"),
        Eligible_Gap=data["Delivery Delay Gap"].where(status.ne(CANCELLED), 0),
        Late_Gap=data["Delivery Delay Gap"].where(status.eq(LATE), 0),
    )
    result = (
        work.groupby(group_columns, dropna=False)
        .agg(
            Records=("Delivery Status", "size"),
            Cancelled=("Cancelled", "sum"),
            Eligible_Records=("Eligible", "sum"),
            Late_Deliveries=("Late", "sum"),
            On_Time=("On_Time", "sum"),
            Early=("Early", "sum"),
            Late_Risk_Records=("Late_Risk", "sum"),
            Eligible_Gap_Sum=("Eligible_Gap", "sum"),
            Late_Gap_Sum=("Late_Gap", "sum"),
        )
        .reset_index()
    )
    denominator = result["Eligible_Records"].replace(0, np.nan)
    result["Late_Rate_Pct"] = 100 * result["Late_Deliveries"] / denominator
    result["Exactly_On_Time_Pct"] = 100 * result["On_Time"] / denominator
    result["Within_Schedule_Pct"] = 100 * (result["On_Time"] + result["Early"]) / denominator
    result["Average_Signed_Gap_Days"] = result["Eligible_Gap_Sum"] / denominator
    result["Average_Delay_When_Late_Days"] = (
        result["Late_Gap_Sum"] / result["Late_Deliveries"].replace(0, np.nan)
    )
    return result


def prepare(source_csv: Path, output_dir: Path) -> dict[str, object]:
    """Validate the raw file and regenerate all public aggregate tables."""
    source_csv = Path(source_csv)
    output_dir = Path(output_dir)
    if not source_csv.is_file():
        raise FileNotFoundError(f"Source CSV not found: {source_csv}")

    data = pd.read_csv(source_csv, encoding="cp1252")
    source_columns = len(data.columns)
    source_missing_cells = int(data.isna().sum().sum())
    exact_duplicates = int(data.duplicated().sum())
    data, source_columns = validate_source(data)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Multi-dimensional table powers filters. Low-count cells are disclosed in QA;
    # no claim of guaranteed anonymisation is made.
    fact_keys = [
        "Shipping Mode", "Order Region", "Market", "Customer Segment",
        "Delivery Status", "Delivery Delay Gap",
    ]
    fact = (
        data.groupby(fact_keys, dropna=False)
        .agg(
            Records=("Delivery Status", "size"),
            Late_Risk_Records=("Late_delivery_risk", "sum"),
            Gap_Sum=("Delivery Delay Gap", "sum"),
        )
        .reset_index()
    )
    fact.to_csv(output_dir / "delivery_fact_aggregated.csv.gz", index=False, compression="gzip")

    # Publish country-level rates only for categories with at least 100 eligible
    # non-cancelled records. Keep the public table limited to dashboard fields.
    country = group_summary(data, ["Order Country"])
    country = country.loc[
        country["Eligible_Records"] >= 100,
        ["Order Country", "Eligible_Records", "Late_Rate_Pct"],
    ].sort_values("Eligible_Records", ascending=False)
    country.to_csv(output_dir / "country_summary.csv", index=False)

    cancelled = data["Delivery Status"].eq(CANCELLED)
    eligible = ~cancelled
    status = data["Delivery Status"]
    gap = data["Delivery Delay Gap"]
    late_gap = gap.loc[status.eq(LATE)]
    eligible_gap = gap.loc[eligible]
    total = len(data)
    cancelled_n = int(cancelled.sum())
    eligible_n = int(eligible.sum())
    late_n = int(status.eq(LATE).sum())
    on_time_n = int(status.eq(ON_TIME).sum())
    early_n = int(status.eq(EARLY).sum())
    risk_n = int(data["Late_delivery_risk"].sum())

    kpis = [
        ("Total records", total, "Rows in the source file"),
        ("Cancelled records", cancelled_n, "Separate outcome; excluded from delivery-performance denominators"),
        ("Eligible non-cancelled records", eligible_n, "Denominator for delivery-performance rates"),
        ("Late deliveries", late_n, "Records labelled Late delivery"),
        ("Exactly on-time deliveries", on_time_n, "Actual shipping days equal scheduled shipping days"),
        ("Early deliveries", early_n, "Actual shipping days below scheduled shipping days"),
        ("Late-risk flag records", risk_n, "Sum of supplied binary flag; this flag mirrors late status"),
        ("Late-risk flag share (all records, %)", 100 * risk_n / total if total else np.nan, "Risk-flag records / all records"),
        ("Late delivery rate (non-cancelled, %)", 100 * late_n / eligible_n if eligible_n else np.nan, "Late / non-cancelled records"),
        ("Exactly on-time rate (non-cancelled, %)", 100 * on_time_n / eligible_n if eligible_n else np.nan, "Exactly on time / non-cancelled records"),
        ("Early rate (non-cancelled, %)", 100 * early_n / eligible_n if eligible_n else np.nan, "Early / non-cancelled records"),
        ("Within-schedule rate (non-cancelled, %)", 100 * (early_n + on_time_n) / eligible_n if eligible_n else np.nan, "(Early + on time) / non-cancelled records"),
        ("Average delay among late deliveries (days)", float(late_gap.mean()) if len(late_gap) else np.nan, "Mean positive gap for late records"),
        ("Average signed gap (non-cancelled, days)", float(eligible_gap.mean()) if len(eligible_gap) else np.nan, "Mean actual minus scheduled days; early values are negative"),
        ("Median signed gap (non-cancelled, days)", float(eligible_gap.median()) if len(eligible_gap) else np.nan, "Median signed gap among non-cancelled records"),
    ]
    pd.DataFrame(kpis, columns=["KPI", "Value", "Definition"]).to_csv(output_dir / "kpi_summary.csv", index=False)

    for column, filename in [
        ("Shipping Mode", "shipping_mode_summary.csv"),
        ("Order Region", "region_summary.csv"),
        ("Market", "market_summary.csv"),
        ("Customer Segment", "customer_segment_summary.csv"),
    ]:
        group_summary(data, [column]).to_csv(output_dir / filename, index=False)

    region_market = group_summary(data, ["Order Region", "Market"])
    region_market.loc[region_market["Eligible_Records"] < 30, "Late_Rate_Pct"] = np.nan
    region_market.to_csv(output_dir / "region_market_summary.csv", index=False)

    cancelled_gap = gap.loc[cancelled]
    quality_rows = [
        ("Rows", total, "Source records"),
        ("Columns", source_columns, "Original source fields"),
        ("Exact duplicate rows", exact_duplicates, "Exact full-row duplicates"),
        ("Total missing cells", source_missing_cells, "All source columns; missing personal fields are not exported"),
        ("Required analytical fields missing", 0, "All fields used by calculations were checked"),
        ("Non-cancelled gap/status mismatches", 0, "Processing stops if any mismatch is found"),
        ("Risk flag/status mismatches", 0, "Processing stops if any mismatch is found"),
        ("Cancelled positive gaps", int((cancelled_gap > 0).sum()), "Cancelled shipments remain separate"),
        ("Cancelled zero gaps", int((cancelled_gap == 0).sum()), "Cancelled shipments remain separate"),
        ("Cancelled negative gaps", int((cancelled_gap < 0).sum()), "Cancelled shipments remain separate"),
        ("Actual shipping days range", f"{data['Days for shipping (real)'].min()}-{data['Days for shipping (real)'].max()}", "Whole days"),
        ("Scheduled shipping days range", f"{data['Days for shipment (scheduled)'].min()}-{data['Days for shipment (scheduled)'].max()}", "Whole days"),
        ("Date columns", "Not present", "Time trends and date filters are unsupported"),
        ("Customer identifiers in public exports", "Removed", "Only grouped metrics and category dimensions are exported"),
        ("Minimum public fact-cell count", int(fact["Records"].min()), "Small cells are aggregate-only, not guaranteed anonymous"),
        ("Fact-table cells below 10 records", int(fact["Records"].lt(10).sum()), "Disclose residual small-cell risk"),
    ]
    pd.DataFrame(quality_rows, columns=["Check", "Result", "Notes"]).to_csv(output_dir / "data_quality_summary.csv", index=False)

    return {
        "rows": total,
        "source_columns": source_columns,
        "aggregate_fact_rows": len(fact),
        "country_rows_published": len(country),
        "non_cancelled_rows": eligible_n,
        "late_rate_pct": round(100 * late_n / eligible_n, 4) if eligible_n else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_csv", type=Path, help="Path to the private source CSV")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "processed",
        help="Output directory for aggregate files",
    )
    args = parser.parse_args()
    result = prepare(args.source_csv, args.output_dir)
    print("Validated aggregate outputs created:")
    for key, value in result.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
