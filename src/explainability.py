import pandas as pd
from src.analytics import detect_demand_anomalies, load_sales_timeseries


def explain_anomalies(df: pd.DataFrame) -> pd.DataFrame:
  data = df.copy()
  data["day_type"] = data["sale_date"].dt.dayofweek.apply(
      lambda d: "Weekend" if d >= 5 else "Weekday"
  )

  # 7-day rolling mean ke muqable kitne % badha ya ghata
  pct_change = (
      (data["units_sold"] - data["rolling_7d_mean"])
      / data["rolling_7d_mean"].replace(0, pd.NA)
      * 100
  )
  data["pct_vs_7d_avg"] = pd.to_numeric(pct_change, errors="coerce").round(1)

  # Usi din us shehar ki average units_sold (city-wide trend samajhne ke liye)
  city_daily_avg = data.groupby(["sale_date", "city"])[
      "units_sold"
  ].transform("mean")
  data["city_same_day_avg"] = city_daily_avg.round(1)

  def _build_reason(row):
    if not row["is_anomaly"]:
      return "Normal demand within expected range."

    pct = row["pct_vs_7d_avg"]
    pct_str = f"{pct:+.1f}%" if pd.notna(pct) else "N/A"
    base_str = (
        f"{row['rolling_7d_mean']:.2f}"
        if pd.notna(row["rolling_7d_mean"])
        else "N/A"
    )
    city_str = (
        f"{row['city_same_day_avg']:.1f}"
        if pd.notna(row["city_same_day_avg"])
        else "N/A"
    )

    if row["anomaly_type"] == "SPIKE":
      driver = (
          "Weekend shopping surge"
          if row["day_type"] == "Weekend"
          else "Unusual weekday demand jump"
      )
      return (
          f"{driver}: sold {row['units_sold']} units vs 7d avg {base_str}"
          f" ({pct_str}, z={row['z_score']}). {row['city']} same-day avg was"
          f" {city_str} units."
      )
    else:
      driver = (
          "Sharp drop on weekend"
          if row["day_type"] == "Weekend"
          else "Sudden weekday demand dip"
      )
      return (
          f"{driver}: sold {row['units_sold']} units vs 7d avg {base_str}"
          f" ({pct_str}, z={row['z_score']}). {row['city']} same-day avg was"
          f" {city_str} units; check stock availability or local slowdown."
      )

  data["explanation"] = data.apply(_build_reason, axis=1)
  return data


if __name__ == "__main__":
  raw_df = load_sales_timeseries()
  anom_df = detect_demand_anomalies(raw_df, window=7, z_threshold=2.0)
  explained_df = explain_anomalies(anom_df)

  only_anomalies = explained_df[explained_df["is_anomaly"]]
  cols = [
      "sale_date",
      "city",
      "product_name",
      "anomaly_type",
      "pct_vs_7d_avg",
      "explanation",
  ]
  print(only_anomalies[cols].head(8).to_string(index=False))