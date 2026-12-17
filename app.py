import pandas as pd
import streamlit as st
from src.analytics import detect_demand_anomalies, load_sales_timeseries
from src.explainability import explain_anomalies
from src.forecast import forecast_next_days

st.set_page_config(
    page_title="Predictive Supply Chain & Demand Anomaly Engine",
    layout="wide",
)

st.title("Predictive Supply Chain & Demand Anomaly Engine")
st.caption(
    "Relational Time-Series Analytics • Anomaly Detection • Explainable AI"
    " (XAI) • 7-Day Forecast"
)


@st.cache_data(ttl=300)
def load_engine_data(window: int, z_threshold: float):
  raw_df = load_sales_timeseries()
  anom_df = detect_demand_anomalies(
      raw_df, window=window, z_threshold=z_threshold
  )
  explained_df = explain_anomalies(anom_df)
  forecast_df = forecast_next_days(raw_df, horizon_days=7)
  return explained_df, forecast_df


st.sidebar.header("Filters & Detection Settings")
z_thresh = st.sidebar.slider(
    "Z-Score Threshold", min_value=1.5, max_value=3.5, value=2.0, step=0.1
)

try:
  df, fc_df = load_engine_data(window=7, z_threshold=z_thresh)
except Exception as e:
  st.error(f"Data load karne mein dikkat aayi: {e}")
  st.stop()

cities = sorted(df["city"].unique())
products = sorted(df["product_name"].unique())

selected_city = st.sidebar.selectbox("City", options=["All"] + cities)
selected_product = st.sidebar.selectbox("Product", options=["All"] + products)

filtered_df = df.copy()
filtered_fc = fc_df.copy()

if selected_city != "All":
  filtered_df = filtered_df[filtered_df["city"] == selected_city]
  filtered_fc = filtered_fc[filtered_fc["city"] == selected_city]

if selected_product != "All":
  filtered_df = filtered_df[filtered_df["product_name"] == selected_product]
  filtered_fc = filtered_fc[filtered_fc["product_name"] == selected_product]

anomalies_df = filtered_df[filtered_df["is_anomaly"]]
spikes_count = int((anomalies_df["anomaly_type"] == "SPIKE").sum())
drops_count = int((anomalies_df["anomaly_type"] == "DROP").sum())
total_units = int(filtered_df["units_sold"].sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Units Sold", f"{total_units:,}")
c2.metric("Total Anomalies", f"{len(anomalies_df)}")
c3.metric("Demand Spikes", f"{spikes_count}")
c4.metric("Demand Drops", f"{drops_count}")

st.subheader("Daily Units Sold vs 7-Day Rolling Average")
daily_trend = (
    filtered_df.groupby("sale_date", as_index=False)[
        ["units_sold", "rolling_7d_mean"]
    ]
    .mean()
    .set_index("sale_date")
)
st.line_chart(daily_trend)

st.subheader("Explainable AI (XAI) — Detected Anomalies")
if anomalies_df.empty:
  st.info("Is filter ke saath koi anomaly nahi mili.")
else:
  xai_cols = [
      "sale_date",
      "city",
      "store_name",
      "product_name",
      "anomaly_type",
      "units_sold",
      "rolling_7d_mean",
      "z_score",
      "explanation",
  ]
  display_anom = anomalies_df[xai_cols].sort_values("sale_date", ascending=False)
  display_anom["sale_date"] = display_anom["sale_date"].dt.date
  st.dataframe(display_anom, use_container_width=True, hide_index=True)

st.subheader("7-Day Demand Forecast")
if filtered_fc.empty:
  st.info("Is filter ke liye forecast data available nahi hai.")
else:
  st.dataframe(
      filtered_fc.sort_values(["forecast_date", "city", "product_name"]),
      use_container_width=True,
      hide_index=True,
  )