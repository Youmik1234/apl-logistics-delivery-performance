# Data and Privacy

The private source CSV contains customer first and last names, customer identifiers, street addresses, ZIP/postal codes, and customer-location coordinates. These fields are not needed for the delivery-performance summaries and are excluded from the public repository and Render dashboard.

The raw source file is intentionally excluded. Do not upload `APL_Logistics.csv` to a public GitHub repository or public deployment. Keep it in a private, access-controlled location and use `src/prepare_aggregates.py` to regenerate the processed outputs.

The dashboard and its download control use grouped aggregate rows only; they do not expose customer-level or shipment-level source rows. However, the multi-dimensional fact table has some small grouped cells. The verified build reports a minimum cell count of 1 and 421 cells below 10 records. The absence of direct identifiers does not guarantee anonymity, because small groups can still carry disclosure risk.

Before redistributing these aggregate files beyond this case study, apply a documented minimum-cell suppression or pooling policy and re-check how this affects totals, rates, and filter results. Do not describe the current aggregate file as anonymous.
