"""Rebuild privacy-safe aggregate files from a private APL Logistics source CSV.

Usage:
    python src/prepare_aggregates.py /path/to/APL_Logistics.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

REQUIRED = {
    "Days for shipping (real)",
    "Days for shipment (scheduled)",
    "Delivery Status",
    "Late_delivery_risk",
    "Shipping Mode",
    "Order Region",
    "Market",
    "Customer Segment",
    "Order Country",
}


def prepare(source_csv: Path, output_dir: Path) -> dict[str, int]:
    if not source_csv.exists():
        raise FileNotFoundError(f"Source CSV not found: {source_csv}")

    data = pd.read_csv(source_csv, encoding="cp1252")
    missing = REQUIRED.difference(data.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    data["Days for shipping (real)"] = pd.to_numeric(
        data["Days for shipping (real)"], errors="coerce"
    )
    data["Days for shipment (scheduled)"] = pd.to_numeric(
        data["Days for shipment (scheduled)"], errors="coerce"
    )
    data["Late_delivery_risk"] = pd.to_numeric(
        data["Late_delivery_risk"], errors="coerce"
    )
    if data[
        ["Days for shipping (real)", "Days for shipment (scheduled)", "Late_delivery_risk"]
    ].isna().any().any():
        raise ValueError("Required shipping-duration or risk values contain missing/non-numeric data.")

    data["Delivery Delay Gap"] = (
        data["Days for shipping (real)"] - data["Days for shipment (scheduled)"]
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    keys = [
        "Shipping Mode", "Order Region", "Market", "Customer Segment",
        "Delivery Status", "Delivery Delay Gap",
    ]
    fact = (
        data.groupby(keys, dropna=False)
        .agg(Records=("Delivery Status", "size"))
        .reset_index()
    )
    fact.to_csv(
        output_dir / "delivery_fact_aggregated.csv.gz",
        index=False,
        compression="gzip",
    )

    country_rows = []
    for country, group in data.groupby("Order Country", dropna=False):
        status = group["Delivery Status"]
        total = len(group)
        cancelled = int(status.eq("Shipping canceled").sum())
        late = int(status.eq("Late delivery").sum())
        on_time = int(status.eq("Shipping on time").sum())
        early = int(status.eq("Advance shipping").sum())
        eligible = total - cancelled
        country_rows.append({
            "Order Country": country,
            "Records": total,
            "Cancelled": cancelled,
            "Late_Deliveries": late,
            "On_Time": on_time,
            "Early": early,
            "Eligible_Records": eligible,
            "Late_Rate_Pct": (late / eligible * 100) if eligible else float("nan"),
            "On_Time_Rate_Pct": (on_time / eligible * 100) if eligible else float("nan"),
        })
    pd.DataFrame(country_rows).to_csv(
        output_dir / "country_summary.csv", index=False
    )

    cancelled_mask = data["Delivery Status"].eq("Shipping canceled")
    eligible = data.loc[~cancelled_mask]
    late_status = data["Delivery Status"].eq("Late delivery").astype(int)
    risk = data["Late_delivery_risk"].astype(int)
    gap = data["Delivery Delay Gap"]
    quality = [
        ("Rows", len(data), "Source records"),
        ("Columns", len(data.columns) - 1, "Original source fields; before adding derived gap"),
        ("Exact duplicate rows", int(data.duplicated().sum()), "Exact full-row duplicates"),
        ("Total missing cells", int(data.isna().sum().sum()), "All source columns"),
        ("Non-cancelled gap/status mismatches", int(((eligible["Delivery Delay Gap"] > 0) != eligible["Delivery Status"].eq("Late delivery")).sum() + ((eligible["Delivery Delay Gap"] == 0) != eligible["Delivery Status"].eq("Shipping on time")).sum() + ((eligible["Delivery Delay Gap"] < 0) != eligible["Delivery Status"].eq("Advance shipping")).sum()), "Expected zero"),
        ("Risk flag/status mismatches", int((risk != late_status).sum()), "Expected zero; risk flag mirrors late status"),
        ("Cancelled positive gaps", int((gap[cancelled_mask] > 0).sum()), "Cancelled records remain separate"),
        ("Cancelled zero gaps", int((gap[cancelled_mask] == 0).sum()), "Cancelled records remain separate"),
        ("Cancelled negative gaps", int((gap[cancelled_mask] < 0).sum()), "Cancelled records remain separate"),
        ("Actual shipping days range", f"{data['Days for shipping (real)'].min()}-{data['Days for shipping (real)'].max()}", "Days"),
        ("Scheduled shipping days range", f"{data['Days for shipment (scheduled)'].min()}-{data['Days for shipment (scheduled)'].max()}", "Days"),
        ("Date columns", "Not present", "Date filters and time trends unavailable"),
        ("Customer identifiers in exports", "Removed", "Only grouped aggregate counts are exported"),
    ]
    pd.DataFrame(quality, columns=["Check", "Result", "Notes"]).to_csv(
        output_dir / "data_quality_summary.csv", index=False
    )

    return {
        "rows": len(data),
        "aggregate_rows": len(fact),
        "countries": len(country_rows),
        "non_cancelled_rows": len(eligible),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_csv", type=Path)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "processed",
    )
    args = parser.parse_args()
    result = prepare(args.source_csv, args.output_dir)
    for key, value in result.items():
        print(f"{key}: {value:,}")


if __name__ == "__main__":
    main()
