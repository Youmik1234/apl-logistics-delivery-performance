from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="APL Logistics | Delivery Performance", page_icon="🚚", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 1.7rem; padding-bottom: 2.5rem;}
[data-testid="stMetric"] {border:1px solid rgba(128,128,128,.22);border-radius:12px;padding:12px 15px;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    return (
        pd.read_csv(DATA / "delivery_fact_aggregated.csv.gz"),
        pd.read_csv(DATA / "country_summary.csv"),
        pd.read_csv(DATA / "data_quality_summary.csv"),
    )

fact, countries, quality = load_data()

# Backward-compatible support for the first public aggregate export.
# These fields are reconstructed from the validated source relationships,
# and are also written explicitly by the updated preparation pipeline.
base_columns = {
    "Shipping Mode", "Order Region", "Market", "Customer Segment",
    "Delivery Status", "Delivery Delay Gap", "Records",
}
missing_columns = base_columns.difference(fact.columns)
if missing_columns:
    st.error(f"Processed data is missing required columns: {sorted(missing_columns)}")
    st.stop()
if fact.empty:
    st.error("Aggregated delivery data is missing.")
    st.stop()

fact["Records"] = pd.to_numeric(fact["Records"], errors="coerce")
fact["Delivery Delay Gap"] = pd.to_numeric(fact["Delivery Delay Gap"], errors="coerce")
if fact[["Records", "Delivery Delay Gap"]].isna().any().any():
    st.error("Processed aggregate data contains missing or non-numeric counts/gaps.")
    st.stop()
if (fact["Records"] <= 0).any():
    st.error("Processed aggregate data contains non-positive record counts.")
    st.stop()

if "Late_Risk_Records" not in fact.columns:
    fact["Late_Risk_Records"] = fact["Records"].where(
        fact["Delivery Status"].eq("Late delivery"), 0
    )
if "Gap_Sum" not in fact.columns:
    fact["Gap_Sum"] = fact["Delivery Delay Gap"] * fact["Records"]

fact["Late_Risk_Records"] = pd.to_numeric(fact["Late_Risk_Records"], errors="coerce")
fact["Gap_Sum"] = pd.to_numeric(fact["Gap_Sum"], errors="coerce")
if fact[["Late_Risk_Records", "Gap_Sum"]].isna().any().any():
    st.error("Processed aggregate data contains invalid risk counts or gap totals.")
    st.stop()
if (fact["Late_Risk_Records"] < 0).any() or (
    fact["Late_Risk_Records"] > fact["Records"]
).any():
    st.error("Processed aggregate data contains invalid late-risk counts.")
    st.stop()
if not (fact["Gap_Sum"] == fact["Delivery Delay Gap"] * fact["Records"]).all():
    st.error("Grouped delay-gap totals do not reconcile. Rebuild the processed data.")
    st.stop()

status = fact["Delivery Status"]
expected_risk = fact["Records"].where(status.eq("Late delivery"), 0)
if not (fact["Late_Risk_Records"] == expected_risk).all():
    st.error("The late-risk flag does not reconcile with delivery status. Do not use this data.")
    st.stop()

delivered = status.ne("Shipping canceled")
gap = fact["Delivery Delay Gap"]
gap_status_valid = (
    ((gap > 0) & status.eq("Late delivery"))
    | ((gap == 0) & status.eq("Shipping on time"))
    | ((gap < 0) & status.eq("Advance shipping"))
    | status.eq("Shipping canceled")
)
if not gap_status_valid.all():
    st.error("Shipping-day gaps do not reconcile with delivery status.")
    st.stop()

CANCELLED = "Shipping canceled"
LATE = "Late delivery"
ON_TIME = "Shipping on time"
EARLY = "Advance shipping"

st.title("🚚 APL Logistics")
st.subheader("Delivery Performance, Delay Risk & Logistics Efficiency")
st.caption("Unified Mentor · Supply Chain Analytics · Descriptive decision-support dashboard")
st.info(
    "This dashboard uses aggregated records only. Delivery Delay Gap = actual shipping days "
    "minus scheduled shipping days. Positive = delayed; zero = exactly on schedule; negative = early."
)

with st.sidebar:
    st.header("Dashboard filters")
    modes = sorted(fact["Shipping Mode"].dropna().unique().tolist())
    regions = sorted(fact["Order Region"].dropna().unique().tolist())
    markets = sorted(fact["Market"].dropna().unique().tolist())
    segments = sorted(fact["Customer Segment"].dropna().unique().tolist())
    selected_modes = st.multiselect("Shipping mode", modes, default=modes)
    selected_regions = st.multiselect("Order region", regions, default=regions)
    selected_markets = st.multiselect("Market", markets, default=markets)
    selected_segments = st.multiselect("Customer segment", segments, default=segments)
    st.caption("Date filtering is unavailable: the supplied source has no order, dispatch, ship or delivery date field.")

filtered = fact[
    fact["Shipping Mode"].isin(selected_modes)
    & fact["Order Region"].isin(selected_regions)
    & fact["Market"].isin(selected_markets)
    & fact["Customer Segment"].isin(selected_segments)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Change one or more filters.")
    st.stop()

def records(mask):
    return int(filtered.loc[mask, "Records"].sum())

all_count = int(filtered["Records"].sum())
cancelled = records(filtered["Delivery Status"].eq(CANCELLED))
eligible = all_count - cancelled
late = records(filtered["Delivery Status"].eq(LATE))
on_time = records(filtered["Delivery Status"].eq(ON_TIME))
early = records(filtered["Delivery Status"].eq(EARLY))
late_rate = late / eligible * 100 if eligible else 0
on_time_rate = on_time / eligible * 100 if eligible else 0
early_rate = early / eligible * 100 if eligible else 0
within_rate = (on_time + early) / eligible * 100 if eligible else 0
risk_count = int(filtered["Late_Risk_Records"].sum())
if risk_count != late:
    st.error("Late-risk flag count does not equal late-delivery status. Rebuild the aggregate data.")
    st.stop()
late_risk_share = risk_count / all_count * 100 if all_count else 0

late_rows = filtered[filtered["Delivery Status"].eq(LATE)]
avg_late_gap = (
    late_rows["Gap_Sum"].sum() / late
    if late else 0
)
eligible_rows = filtered[filtered["Delivery Status"].ne(CANCELLED)]
eligible_n = int(eligible_rows["Records"].sum())
avg_signed_gap = (
    eligible_rows["Gap_Sum"].sum() / eligible_n
    if eligible_n else 0
)

st.markdown("### Delivery performance overview")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Records in selection", f"{all_count:,}")
k2.metric("Late delivery rate", f"{late_rate:.2f}%")
k3.metric("Exactly on-time rate", f"{on_time_rate:.2f}%")
k4.metric("Average delay when late", f"{avg_late_gap:.2f} days")
k5.metric("Late-risk flag share", f"{late_risk_share:.2f}%")
k6, k7, k8 = st.columns(3)
k6.metric("Early delivery rate", f"{early_rate:.2f}%")
k7.metric("Within-schedule rate", f"{within_rate:.2f}%")
k8.metric("Cancelled records", f"{cancelled:,}")
st.caption("Delivery outcome rates exclude cancelled records. Late-risk flag share uses all records; the supplied risk flag mirrors late status.")

overview, modes_tab, geo_tab, segment_tab, data_tab = st.tabs([
    "Performance overview", "Shipping mode comparison", "Regional & market diagnostics",
    "Customer segment impact", "Data quality & methodology"
])

with overview:
    left, right = st.columns([1, 1])
    status = pd.DataFrame({
        "Delivery outcome": ["Late", "Exactly on time", "Early", "Cancelled"],
        "Records": [late, on_time, early, cancelled],
    })
    with left:
        st.plotly_chart(px.pie(status, names="Delivery outcome", values="Records", hole=.48,
                               title="Delivery outcome distribution"), use_container_width=True)
    with right:
        gaps = (
            eligible_rows.groupby("Delivery Delay Gap", as_index=False)["Records"].sum()
            .sort_values("Delivery Delay Gap")
            .rename(columns={"Delivery Delay Gap": "Delay gap (days)"})
        )
        fig = px.bar(gaps, x="Delay gap (days)", y="Records", text="Records",
                     title="Delivery delay-gap distribution (non-cancelled)")
        fig.add_vline(x=0, line_dash="dash", annotation_text="Scheduled day")
        st.plotly_chart(fig, use_container_width=True)
    a, b = st.columns(2)
    a.metric("Average signed gap", f"{avg_signed_gap:.2f} days")
    b.metric("Late deliveries", f"{late:,}")
    st.plotly_chart(
        px.bar(pd.DataFrame({
            "Late delivery risk flag": ["1 - Risk flagged", "0 - Not flagged"],
            "Records": [risk_count, all_count - risk_count],
        }), x="Late delivery risk flag", y="Records", text="Records",
              title="Late_delivery_risk flag distribution"),
        use_container_width=True,
    )

with modes_tab:
    work = filtered.assign(
        Eligible=filtered["Records"].where(filtered["Delivery Status"].ne(CANCELLED), 0),
        Late=filtered["Records"].where(filtered["Delivery Status"].eq(LATE), 0),
        On_Time=filtered["Records"].where(filtered["Delivery Status"].eq(ON_TIME), 0),
        Early=filtered["Records"].where(filtered["Delivery Status"].eq(EARLY), 0),
    )
    mode_rows = work.groupby("Shipping Mode")[["Records", "Eligible", "Late", "On_Time", "Early"]].sum().reset_index()
    mode_rows["Late rate (%)"] = mode_rows["Late"] / mode_rows["Eligible"] * 100
    mode_rows["Exactly on-time (%)"] = mode_rows["On_Time"] / mode_rows["Eligible"] * 100
    mode_rows["Within schedule (%)"] = (mode_rows["On_Time"] + mode_rows["Early"]) / mode_rows["Eligible"] * 100
    fig = px.bar(mode_rows.sort_values("Late rate (%)", ascending=False), x="Shipping Mode",
                 y="Late rate (%)", text="Late rate (%)", title="Late-delivery rate by shipping mode")
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(yaxis_range=[0, 110], xaxis_title="", yaxis_title="Late deliveries (%)")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(mode_rows.style.format({
        "Late rate (%)": "{:.2f}%", "Exactly on-time (%)": "{:.2f}%",
        "Within schedule (%)": "{:.2f}%"
    }), use_container_width=True, hide_index=True)
    st.warning("Scheduled durations differ by mode (Same Day: 0; First Class: 1; Second Class: 2; Standard Class: 4 days). Observed differences do not prove causation.")

with geo_tab:
    geo = filtered.assign(
        Eligible=filtered["Records"].where(filtered["Delivery Status"].ne(CANCELLED), 0),
        Late=filtered["Records"].where(filtered["Delivery Status"].eq(LATE), 0),
    ).groupby(["Order Region", "Market"])[["Eligible", "Late"]].sum().reset_index()
    geo["Late rate (%)"] = (geo["Late"] / geo["Eligible"] * 100).where(geo["Eligible"] >= 30)
    matrix = geo.pivot(index="Order Region", columns="Market", values="Late rate (%)")
    st.plotly_chart(px.imshow(matrix, labels=dict(x="Market", y="Order region", color="Late rate (%)"),
                              aspect="auto", color_continuous_scale="Reds",
                              title="Regional × market late-delivery heatmap"),
                    use_container_width=True)
    st.caption("Cells with fewer than 30 eligible records are suppressed.")
    region = geo.groupby("Order Region")[["Eligible", "Late"]].sum().reset_index()
    region["Late rate (%)"] = region["Late"] / region["Eligible"] * 100
    st.dataframe(region.sort_values("Late rate (%)", ascending=False).style.format(
        {"Late rate (%)": "{:.2f}%"}), use_container_width=True, hide_index=True)
    all_filters = (
        set(selected_modes) == set(modes) and set(selected_regions) == set(regions)
        and set(selected_markets) == set(markets) and set(selected_segments) == set(segments)
    )
    if all_filters:
        view = countries[countries["Eligible_Records"] >= 300].nlargest(12, "Late_Rate_Pct")
        st.plotly_chart(px.bar(view.sort_values("Late_Rate_Pct"), x="Late_Rate_Pct",
                               y="Order Country", orientation="h", text="Late_Rate_Pct",
                               title="Highest late-rate destination countries (min. 300 eligible records)"),
                        use_container_width=True)
    else:
        st.caption("Country ranking is shown only when all filters are set to All.")

with segment_tab:
    seg = filtered.assign(
        Eligible=filtered["Records"].where(filtered["Delivery Status"].ne(CANCELLED), 0),
        Late=filtered["Records"].where(filtered["Delivery Status"].eq(LATE), 0),
        On_Time=filtered["Records"].where(filtered["Delivery Status"].eq(ON_TIME), 0),
        Early=filtered["Records"].where(filtered["Delivery Status"].eq(EARLY), 0),
    ).groupby("Customer Segment")[["Records", "Eligible", "Late", "On_Time", "Early"]].sum().reset_index()
    seg["Late rate (%)"] = seg["Late"] / seg["Eligible"] * 100
    seg["Within schedule (%)"] = (seg["On_Time"] + seg["Early"]) / seg["Eligible"] * 100
    st.plotly_chart(px.bar(seg, x="Customer Segment", y="Late rate (%)", text="Late rate (%)",
                           title="Late-delivery rate by customer segment"), use_container_width=True)
    st.dataframe(seg.style.format({"Late rate (%)": "{:.2f}%", "Within schedule (%)": "{:.2f}%"}),
                 use_container_width=True, hide_index=True)

with data_tab:
    st.markdown("### Source-data quality checks")
    st.dataframe(quality, use_container_width=True, hide_index=True)
    st.markdown("### KPI definitions")
    st.markdown("""
    - Delivery Delay Gap = actual shipping days − scheduled shipping days.
    - Positive gap = delayed; zero = exactly on schedule; negative = early.
    - Late delivery rate = late deliveries / non-cancelled records.
    - Exactly on-time rate = on-time deliveries / non-cancelled records.
    - Within-schedule rate = (early + exactly on-time) / non-cancelled records.
    - Average delay when late = weighted mean positive delay gap among late deliveries.
    - Late-risk flag share = risk-flagged records / all records. The supplied flag mirrors late status.
    """)
    st.markdown("### Interpretation limitations")
    st.markdown("""
    - No order, dispatch, ship or delivery dates are present; date filters and time trends are unavailable.
    - No carrier, route, warehouse, customs, weather or exception-code fields exist to prove delay causes.
    - Customer latitude/longitude are not verified delivery-destination coordinates.
    - Mode, region, market and segment differences are descriptive associations, not causal effects.
    - Do not use Delivery Status to predict Late_delivery_risk; this would cause target leakage.
    """)
    export_cols = ["Shipping Mode", "Order Region", "Market", "Customer Segment",
                   "Delivery Status", "Delivery Delay Gap", "Records"]
    st.download_button("Download filtered aggregate data (no customer identifiers)",
                       data=filtered[export_cols].to_csv(index=False).encode("utf-8"),
                       file_name="apl_logistics_filtered_aggregates.csv", mime="text/csv")

st.divider()
st.caption("Unified Mentor · APL Logistics case study · Preliminary descriptive decision support only.")
