from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="APL Logistics | Delivery Performance", page_icon="🚚", layout="wide")
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = ["#16818b", "#5b7cce", "#e3a44b", "#68a68e", "#9a87ce"]
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
  --apl-ink: #102a43;
  --apl-muted: #627d98;
  --apl-teal: #16818b;
  --apl-line: #e4ebf2;
  --apl-surface: #ffffff;
}
html, body, [class*="css"] {
  font-family: "DM Sans", "Segoe UI", sans-serif;
}
.stApp {
  background:
    radial-gradient(circle at 92% 2%, rgba(22,129,139,.08), transparent 24rem),
    linear-gradient(180deg, #f5f8fc 0%, #eef3f8 100%);
  color: var(--apl-ink);
}
[data-testid="stHeader"] {
  background: rgba(245,248,252,.82);
}
.block-container {
  max-width: 1480px;
  padding: 2.0rem 2.4rem 3.0rem;
}
[data-testid="stHeading"] h1 {
  color: #102a43;
  font-family: "Manrope", "Segoe UI", sans-serif;
  font-size: clamp(2.05rem, 3vw, 2.8rem);
  font-weight: 800;
  letter-spacing: -1.35px;
  margin: .05rem 0 .15rem;
}
[data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {
  color: #173b57;
  font-family: "Manrope", "Segoe UI", sans-serif;
  font-weight: 700;
  letter-spacing: -.35px;
}
.apl-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: #16818b;
  font-size: .72rem;
  font-weight: 700;
  letter-spacing: 1.45px;
  text-transform: uppercase;
  margin: 0 0 .45rem 2px;
}
.apl-eyebrow:before {
  content: "";
  width: 22px;
  height: 2px;
  border-radius: 2px;
  background: #16818b;
}
.apl-subtitle {
  color: #486581;
  font-family: "Manrope", "Segoe UI", sans-serif;
  font-size: 1.08rem;
  font-weight: 600;
  margin: -.05rem 0 .55rem;
}
.apl-meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: .7rem 0 1.15rem;
}
.apl-meta-pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 11px;
  border: 1px solid #dce7ef;
  border-radius: 999px;
  background: rgba(255,255,255,.78);
  color: #486581;
  font-size: .76rem;
  font-weight: 600;
}
[data-testid="stMetric"] {
  min-height: 116px;
  background: rgba(255,255,255,.94);
  border: 1px solid #e3ebf2;
  border-radius: 17px;
  padding: 17px 18px 15px;
  box-shadow: 0 7px 24px rgba(16,42,67,.055);
  transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
[data-testid="stMetric"]:hover {
  transform: translateY(-2px);
  border-color: #b8d7dc;
  box-shadow: 0 12px 28px rgba(16,42,67,.09);
}
[data-testid="stMetricLabel"] {
  color: #627d98 !important;
  font-size: .78rem !important;
  font-weight: 600 !important;
}
[data-testid="stMetricValue"] {
  color: #102a43 !important;
  font-family: "Manrope", "Segoe UI", sans-serif;
  font-size: clamp(1.45rem, 2vw, 1.9rem) !important;
  font-weight: 800 !important;
  letter-spacing: -.7px;
}
[data-testid="stMetricDelta"] {font-size: .75rem;}
[data-testid="stSidebar"] {
  background: linear-gradient(165deg, #102a43 0%, #153e58 58%, #14566a 100%);
  border-right: 1px solid rgba(255,255,255,.08);
}
[data-testid="stSidebar"] > div:first-child {
  background: transparent;
}
[data-testid="stSidebar"] [data-testid="stHeading"] h1,
[data-testid="stSidebar"] [data-testid="stHeading"] h2,
[data-testid="stSidebar"] [data-testid="stHeading"] h3,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] .stCaption,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
  color: #edf5fa !important;
}
[data-testid="stSidebar"] [data-testid="stHeading"] h2 {
  font-size: 1.12rem;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
  color: #c8d9e5 !important;
  font-size: .84rem;
  line-height: 1.5;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div {
  background: #f8fbfd;
  border: 1px solid #d8e5ec;
  border-radius: 10px;
}
[data-testid="stSidebar"] [data-baseweb="select"] * {
  color: #173b57 !important;
}
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="tag"] {
  background: #dceff0;
  border: 0;
  border-radius: 7px;
}
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="tag"] * {
  color: #155e66 !important;
}
[data-testid="stTabs"] [data-baseweb="tab-list"] {
  gap: 7px;
  padding: 7px;
  background: rgba(226,235,243,.78);
  border: 1px solid #e1e9f0;
  border-radius: 14px;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
  height: 42px;
  padding: 0 16px;
  border-radius: 10px;
  color: #526b80;
  font-size: .84rem;
  font-weight: 600;
}
[data-testid="stTabs"] [aria-selected="true"] {
  background: #ffffff !important;
  color: #126f79 !important;
  box-shadow: 0 2px 8px rgba(16,42,67,.08);
}
[data-testid="stPlotlyChart"] {
  background: rgba(255,255,255,.94);
  border: 1px solid #e4ebf2;
  border-radius: 17px;
  padding: 8px 8px 2px;
  box-shadow: 0 6px 22px rgba(16,42,67,.045);
}
[data-testid="stDataFrame"] {
  overflow: hidden;
  border: 1px solid #e2eaf1;
  border-radius: 13px;
  background: #fff;
}
[data-testid="stAlert"] {
  border-radius: 13px;
  border: 1px solid #dce8ef;
}
.stDownloadButton button,
.stButton button {
  border-radius: 10px;
  font-weight: 650;
  border: 1px solid #c9dce4;
}
.stDownloadButton button {
  background: #126f79;
  color: #fff;
  border: 0;
  padding: .55rem 1rem;
}
.stDownloadButton button:hover {
  background: #0e5c66;
  color: #fff;
}
hr {
  border-color: #e1e9f0;
}
[data-testid="stCaptionContainer"] {
  color: #72879b;
}
@media (max-width: 900px) {
  .block-container {padding: 1.35rem 1.05rem 2rem;}
  [data-testid="stTabs"] [data-baseweb="tab"] {padding: 0 9px; font-size: .75rem;}
  [data-testid="stMetric"] {min-height: 100px; padding: 13px;}
}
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

st.markdown('<div class="apl-eyebrow">Global supply chain · Delivery intelligence</div>', unsafe_allow_html=True)
st.title("APL Logistics")
st.markdown('<div class="apl-subtitle">Delivery Performance, Delay Risk & Logistics Efficiency</div>', unsafe_allow_html=True)
st.markdown("""
<div class="apl-meta-row">
  <span class="apl-meta-pill">180,519 source records</span>
  <span class="apl-meta-pill">5 interactive analytics views</span>
  <span class="apl-meta-pill">Aggregate data only</span>
  <span class="apl-meta-pill">Unified Mentor · Supply Chain Analytics</span>
</div>
""", unsafe_allow_html=True)
st.info(
    "This dashboard uses aggregated records only. Delivery Delay Gap = actual shipping days "
    "minus scheduled shipping days. Positive = delayed; zero = exactly on schedule; negative = early."
)

with st.sidebar:
    st.header("Explore the data")
    st.markdown("Adjust the filters below to focus the dashboard on a shipping mode, region, market or customer segment.")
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
                               title="Delivery outcome distribution"), width="stretch")
    with right:
        gaps = (
            eligible_rows.groupby("Delivery Delay Gap", as_index=False)["Records"].sum()
            .sort_values("Delivery Delay Gap")
            .rename(columns={"Delivery Delay Gap": "Delay gap (days)"})
        )
        fig = px.bar(gaps, x="Delay gap (days)", y="Records", text="Records",
                     title="Delivery delay-gap distribution (non-cancelled)")
        fig.add_vline(x=0, line_dash="dash", annotation_text="Scheduled day")
        st.plotly_chart(fig, width="stretch")
    a, b = st.columns(2)
    a.metric("Average signed gap", f"{avg_signed_gap:.2f} days")
    b.metric("Late deliveries", f"{late:,}")
    st.plotly_chart(
        px.bar(pd.DataFrame({
            "Late delivery risk flag": ["1 - Risk flagged", "0 - Not flagged"],
            "Records": [risk_count, all_count - risk_count],
        }), x="Late delivery risk flag", y="Records", text="Records",
              title="Late_delivery_risk flag distribution"),
        width="stretch",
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
    st.plotly_chart(fig, width="stretch")
    st.dataframe(mode_rows.style.format({
        "Late rate (%)": "{:.2f}%", "Exactly on-time (%)": "{:.2f}%",
        "Within schedule (%)": "{:.2f}%"
    }), width="stretch", hide_index=True)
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
                    width="stretch")
    st.caption("Cells with fewer than 30 eligible records are suppressed.")
    region = geo.groupby("Order Region")[["Eligible", "Late"]].sum().reset_index()
    region["Late rate (%)"] = region["Late"] / region["Eligible"] * 100
    st.dataframe(region.sort_values("Late rate (%)", ascending=False).style.format(
        {"Late rate (%)": "{:.2f}%"}), width="stretch", hide_index=True)
    all_filters = (
        set(selected_modes) == set(modes) and set(selected_regions) == set(regions)
        and set(selected_markets) == set(markets) and set(selected_segments) == set(segments)
    )
    if all_filters:
        view = countries[countries["Eligible_Records"] >= 300].nlargest(12, "Late_Rate_Pct")
        st.plotly_chart(px.bar(view.sort_values("Late_Rate_Pct"), x="Late_Rate_Pct",
                               y="Order Country", orientation="h", text="Late_Rate_Pct",
                               title="Highest late-rate destination countries (min. 300 eligible records)"),
                        width="stretch")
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
                           title="Late-delivery rate by customer segment"), width="stretch")
    st.dataframe(seg.style.format({"Late rate (%)": "{:.2f}%", "Within schedule (%)": "{:.2f}%"}),
                 width="stretch", hide_index=True)

with data_tab:
    st.markdown("### Source-data quality checks")
    st.dataframe(quality, width="stretch", hide_index=True)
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
