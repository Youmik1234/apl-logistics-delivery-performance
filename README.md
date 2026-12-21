# APL Logistics — Delivery Performance & Delay Risk Analytics

**Unified Mentor · Supply Chain Analytics case study**

[![Live Demo](https://img.shields.io/badge/Live%20Dashboard-Render-46E3B7?logo=render&logoColor=white)](https://apl-logistics-delivery-performance.onrender.com)

## Live dashboard

**[Open the APL Logistics Delivery Performance Dashboard](https://apl-logistics-delivery-performance.onrender.com)**

The dashboard is hosted on Render and redeploys automatically when changes are pushed to the main branch.

A descriptive delivery-performance analytics project using the supplied APL Logistics case-study dataset. The project analyses delay gaps, on-time/early/late outcomes, shipping-mode comparisons, regional and market differences, and customer-segment performance through an interactive Streamlit dashboard.

## Interactive dashboard modules
- Delivery performance KPIs and outcome distribution
- Delay-gap distribution
- Shipping-mode comparison with late, exactly-on-time and within-schedule rates
- Region × market late-rate heatmap
- Customer-segment comparison
- Filters for shipping mode, order region, market and customer segment
- Filtered aggregate-data download (no customer-level rows)

## Data protection
The public repository and dashboard use only grouped aggregate records. The original CSV contains customer names and addresses and is intentionally excluded. The multi-dimensional aggregate table still contains low-count groups; removing direct identifiers does not guarantee anonymity. The data-quality tab reports the minimum cell count and the number of cells below 10. Apply a documented suppression or pooling policy before redistribution beyond this case study.

**Date-range filtering is unavailable** because the supplied CSV has no order, dispatch, ship or delivery date field.

## Initial results
- 180,519 dataset records; 40 source columns
- 7,754 cancelled records, kept separate from delivery-performance denominators
- Late delivery rate among non-cancelled records: **57.29%**
- Exactly on-time rate: **18.64%**
- Early delivery rate: **24.07%**
- Within-schedule rate (early + exactly on-time): **42.71%**
- Average delay among late deliveries: **1.62 days**
- Late-risk flag share across all records: **54.83%**

These are descriptive calculations from the supplied file, not evidence of causal factors or predictive performance.

## Repository contents

```text
.
├── app.py
├── data/processed/            # Aggregate-only CSVs; no customer-level rows
├── docs/
│   ├── methodology.md
│   ├── data_dictionary.md
│   └── data_privacy.md
├── src/prepare_aggregates.py  # Rebuild processed data from private source CSV
├── tests/test_aggregates.py
├── .github/workflows/tests.yml
├── .streamlit/config.toml
└── requirements.txt
```

## Run the dashboard locally

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Rebuild aggregate data from your private source CSV

Keep the original CSV outside the public repository. With the source file available locally, run:

```bash
python src/prepare_aggregates.py /path/to/APL_Logistics.csv
```

The script reads Windows-1252 encoding and recreates the CSVs in `data/processed/`. Only grouped counts and summary measures are exported.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py src tests
```

GitHub Actions runs aggregate consistency tests and Python compilation checks.

## Data privacy
The source CSV includes customer first/last names, customer IDs, street addresses, ZIP codes and customer coordinates. **The raw CSV is intentionally excluded**. The dashboard reads only aggregate summaries and never displays raw customer-level records. Do not upload the original `APL_Logistics.csv` to a public GitHub repository or public deployment.

## Important analytical limitations
- `Late_delivery_risk` matches the `Late delivery` status indicator. It is not an independent target for prediction.
- Cancelled records contain positive, zero and negative delay gaps; they are reported separately and excluded from delivery-performance rates.
- No date columns are supplied, so time trends and date filters are not available.
- No carrier, route, warehouse, customs, weather, inventory or exception-code fields are present. Delay causes cannot be proven.
- Latitude/longitude fields describe customer locations; they are not verified delivery-destination coordinates. The regional heatmap is categorical, not a route map.
- Mode, region, market and segment differences are descriptive associations, not causal effects.
- Shipping modes have different scheduled durations, so their late rates should be interpreted in the context of their respective targets.

See [Methodology and Findings](docs/methodology.md), [Data Dictionary](docs/data_dictionary.md), and [Data and Privacy](docs/data_privacy.md).
