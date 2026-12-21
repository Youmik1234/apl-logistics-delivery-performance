# Methodology and Findings

## Project scope
This project analyses delivery performance, delivery-delay gaps, shipping-mode outcomes, regional/market differences, and customer-segment differences in the supplied APL Logistics case-study CSV.

## Dataset
- 180,519 records and 40 source columns.
- Source encoding: Windows-1252 (cp1252).
- 0 exact duplicate full rows.
- 11 missing cells: 8 missing customer surnames and 3 missing customer ZIP codes.
- No order, dispatch, ship, or delivery date field is present.
- Customer names, street address, customer identifiers, and postal codes occur in the private source. They are not included in the published dashboard data.

## Data preparation
1. Read the source CSV using Windows-1252 encoding.
2. Validate required delivery, risk, schedule, mode, region, market, and segment fields.
3. Calculate Delivery Delay Gap = Days for shipping (real) - Days for shipment (scheduled).
4. Classify positive gaps as delayed, zero as exactly on schedule, and negative as early.
5. Treat Shipping canceled as a separate outcome and exclude it from delivery-performance denominators.
6. Compare calculated gap classes with the Delivery Status labels.
7. Aggregate by shipping mode, order region, market, customer segment, delivery status, and delay gap. Only grouped counts are published.

## KPI definitions
- **Late delivery rate** = late deliveries / non-cancelled records.
- **Exactly on-time rate** = records with Delivery Status = Shipping on time / non-cancelled records.
- **Early rate** = Advance shipping / non-cancelled records.
- **Within-schedule rate** = (early + exactly on-time) / non-cancelled records.
- **Average delay among late deliveries** = weighted mean positive delay gap for records labelled Late delivery.
- **Average signed gap** = weighted mean Delivery Delay Gap across non-cancelled records; early deliveries have negative values.
- **Late-risk flag share** = sum of Late_delivery_risk / all records. The supplied flag exactly mirrors the late-delivery status.

## Findings
- 98,977 late, 32,196 exactly on-time, 41,592 early, and 7,754 cancelled records.
- Excluding cancellations (172,765 eligible records), late rate is 57.29%, exactly on-time rate is 18.64%, early rate is 24.07%, and within-schedule rate is 42.71%.
- Average delay among late deliveries is 1.62 days. Average signed gap among non-cancelled records is 0.57 days.
- Late_delivery_risk equals the indicator for Delivery Status = Late delivery for all records. It is not an independent prediction target.
- First Class has a 100.00% late rate (26,513 non-cancelled records); Second Class 79.83%; Same Day 47.93%; Standard Class 39.77%.
- Scheduled shipping durations differ by mode: Same Day = 0 days, First Class = 1 day, Second Class = 2 days, Standard Class = 4 days. Mode comparisons must account for these different targets.
- Market late rates range from 56.84% (Africa) to 57.69% (Europe).
- Customer-segment late rates are close: Home Office 57.59%, Consumer 57.31%, Corporate 57.08%.
- Highest regional rate among regions with more than 1,000 eligible records is Central Africa at 60.15% (1,616 eligible records).

## Limitations
- No date field: no date-range filter, time trend, seasonality, or time-based forecast can be produced.
- No carrier, warehouse, handling, customs, weather, route, service-exception, or inventory fields: delay causes cannot be proven.
- Late_delivery_risk is fully aligned with late status, so it must not be used as an independent prediction label with Delivery Status.
- Latitude and longitude describe customer location; they are not verified destination coordinates. The dashboard uses a categorical region-by-market heatmap, not a route map.
- Market and segment comparisons are observational and do not prove causal effects.
- The dataset contains personal information. Only aggregate outputs are published.

## Recommendations
1. Review First Class and Second Class service targets, dispatch cut-offs, and operational processes.
2. Investigate Central Africa and other high-volume regional lanes with operations teams; use the results as a screening signal, not a root-cause finding.
3. Review early and late shipment definitions and how cancelled shipments are handled in SLA reporting.
4. Obtain carrier, origin/destination, route, hub, customs, exception, inventory, and event-timestamp data to investigate operational causes.
5. Add verified date fields and unique shipment identifiers before building date filters, time trends, or predictive risk models.
6. Validate SLA definitions and cancellation treatment with the data owner before using these KPIs operationally.
