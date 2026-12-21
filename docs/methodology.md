# Methodology and Findings

## 1. Scope

This project analyses delivery performance in the supplied APL Logistics case-study CSV. It compares delivery outcomes and shipping-day gaps by shipping mode, order region, market, and customer segment. It is descriptive decision support, not a causal delay model or a validated predictive system.

## 2. Dataset and source checks

- 180,519 source records and 40 columns.
- Source encoding: Windows-1252 (`cp1252`).
- 0 exact duplicate full rows.
- 11 missing cells: 8 customer surnames and 3 customer ZIP codes.
- 0 missing values in required analytical fields.
- Actual shipping duration ranges from 0 to 6 whole days; scheduled duration ranges from 0 to 4 whole days.
- No order date, dispatch date, ship date, or delivery date column is present.

The private source includes customer names, IDs, street addresses, ZIP codes, and customer-location coordinates. These fields are not included in the published aggregate tables.

## 3. Preparation and validation

1. Read the private source CSV using Windows-1252 encoding.
2. Require the shipping durations, status, risk flag, shipping mode, region, market, segment, and country fields.
3. Check required fields for missing or non-finite values.
4. Require shipping durations to be non-negative whole days and the risk flag to be binary (0 or 1).
5. Restrict delivery status to the four values present in the dataset: `Late delivery`, `Shipping on time`, `Advance shipping`, and `Shipping canceled`.
6. Calculate `Delivery Delay Gap = Days for shipping (real) − Days for shipment (scheduled)`.
7. Verify that positive, zero, and negative gaps correspond to late, on-time, and early status for every non-cancelled record. The preparation script stops when a mismatch is found.
8. Verify that `Late_delivery_risk` equals the late-status indicator for every record. The preparation script stops when a mismatch is found.
9. Keep `Shipping canceled` separate and exclude it from delivery-performance rate denominators.
10. Group counts and summary metrics by dashboard dimensions. The raw source file is not copied to the output directory.

## 4. KPI definitions

- **Late delivery rate** = late records ÷ non-cancelled records.
- **Exactly on-time rate** = on-time records ÷ non-cancelled records.
- **Early rate** = early records ÷ non-cancelled records.
- **Within-schedule rate** = (early + exactly on-time records) ÷ non-cancelled records.
- **Average delay among late deliveries** = mean positive shipping-day gap among late records.
- **Average signed gap** = mean actual minus scheduled shipping days among non-cancelled records. Early deliveries contribute negative values.
- **Late-risk flag share** = records with risk flag 1 ÷ all records, including cancellations.

## 5. Verified overall results

| Outcome / KPI | Result |
|---|---:|
| Total source records | 180,519 |
| Late delivery | 98,977 |
| Shipping on time | 32,196 |
| Advance shipping | 41,592 |
| Shipping canceled | 7,754 |
| Eligible non-cancelled records | 172,765 |
| Late delivery rate | 57.29% |
| Exactly on-time rate | 18.64% |
| Early rate | 24.07% |
| Within-schedule rate | 42.71% |
| Average delay among late deliveries | 1.62 days |
| Average signed gap among non-cancelled records | 0.57 days |
| Late-risk flag share across all records | 54.83% |

The four status counts reconcile to 180,519. The three delivered-outcome counts reconcile to the 172,765 non-cancelled denominator.

## 6. Descriptive comparisons

- **Shipping mode:** First Class has a 100.00% late rate (26,513 non-cancelled records); Second Class 79.83%; Same Day 47.93%; Standard Class 39.77%.
- **Scheduled duration differs by mode:** Same Day = 0 days; First Class = 1 day; Second Class = 2 days; Standard Class = 4 days. Interpret mode comparisons against each mode's own scheduled target.
- **Market:** late rates range from 56.84% (Africa) to 57.69% (Europe).
- **Customer segment:** Home Office 57.59%, Consumer 57.31%, Corporate 57.08%.
- **Order region:** Central Africa has a 60.15% late rate among 1,616 eligible records, the highest regional rate among regions with at least 1,000 eligible records.

These are descriptive comparisons; they do not show that a shipping mode, market, or segment causes delays.

## 7. Limitations and controls

- `Late_delivery_risk` is identical to the `Late delivery` status indicator in this dataset. It is not an independent prediction target. Using status to predict this flag would cause target leakage.
- With no date fields, date filters, time trends, seasonality analysis, and time-based forecasting are unsupported.
- No carrier, warehouse, route, customs, weather, inventory, or service-exception fields are present. The data cannot establish operational root causes.
- `Latitude` and `Longitude` refer to customer locations, not verified delivery-destination coordinates. No route map or road-distance claim is made.
- The fields provided do not establish a validated unique shipment identifier. Report 180,519 as source records, not as unique shipments.
- The source's cancelled records have positive, zero, and negative gaps. They are kept separate and are not used to compute delivery-performance rates.
- Some multi-dimensional aggregate cells have fewer than 10 records (minimum cell size 1; 421 cells below 10). No direct identifiers are exported, but the aggregate table is not guaranteed anonymous. Apply suppression or pooling before wider redistribution.

## 8. Recommendations

1. Review First Class and Second Class processes against their respective scheduled service targets.
2. Investigate high-rate regions with operations teams, treating the results as a screening signal rather than a root-cause conclusion.
3. Validate cancellation reporting and KPI definitions with the data owner.
4. Obtain verified event timestamps, carrier, warehouse, origin/destination, route, customs, and exception data before performing time-trend or root-cause analysis.
5. Use an independently defined pre-delivery outcome and predictors before attempting a delay-risk model.
