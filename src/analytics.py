import numpy as np
import pandas as pd
from src.db import fetch_dataframe


def load_sales_timeseries() -> pd.DataFrame:
  query = """
        SELECT 
            sl.sale_id,
            sl.sale_date,
            sl.product_id,
            p.product_name,
            p.category,
            p.unit_price,
            sl.store_id,
            s.store_name,
            s.city,
            sl.units_sold,
            (sl.units_sold * p.unit_price) AS revenue
        FROM sales_log sl
        JOIN products p ON sl.product_id = p.product_id
        JOIN stores s ON sl.store_id = s.store_id
        ORDER BY sl.store_id, sl.product_id, sl.sale_date;
    """
  df = fetch_dataframe(query)
  df["sale_date"] = pd.to_datetime(df["sale_date"])
  return df


def detect_demand_anomalies(
    df: pd.DataFrame, window: int = 7, z_threshold: float = 2.0
) -> pd.DataFrame:
  data = df.copy()
  data = data.sort_values(["store_id", "product_id", "sale_date"]).reset_index(
      drop=True
  )

  group_keys = ["store_id", "product_id"]

  # Past `window` days ka rolling mean aur std (current day ko leak hone se bachane ke liye shift(1))
  rolling_mean = (
      data.groupby(group_keys)["units_sold"]
      .transform(
          lambda s: s.shift(1).rolling(window=window, min_periods=3).mean()
      )
  )
  rolling_std = (
      data.groupby(group_keys)["units_sold"]
      .transform(
          lambda s: s.shift(1).rolling(window=window, min_periods=3).std()
      )
  )

  data["rolling_7d_mean"] = rolling_mean.round(2)
  data["rolling_7d_std"] = rolling_std.round(2)

  # Agar std 0 ya NaN ho toh z_score 0 rakho
  safe_std = rolling_std.replace(0, np.nan)
  data["z_score"] = ((data["units_sold"] - rolling_mean) / safe_std).fillna(
      0.0
  ).round(2)

  data["anomaly_type"] = np.where(
      data["z_score"] >= z_threshold,
      "SPIKE",
      np.where(data["z_score"] <= -z_threshold, "DROP", "NORMAL"),
  )
  data["is_anomaly"] = data["anomaly_type"] != "NORMAL"

  return data


if __name__ == "__main__":
  raw_df = load_sales_timeseries()
  result_df = detect_demand_anomalies(raw_df, window=7, z_threshold=2.0)

  anomalies = result_df[result_df["is_anomaly"]]
  print(f"Total records analyzed: {len(result_df)}")
  print(
      f"Anomalies detected: {len(anomalies)} "
      f"(Spikes: {(anomalies['anomaly_type'] == 'SPIKE').sum()}, "
      f"Drops: {(anomalies['anomaly_type'] == 'DROP').sum()})"
  )
  print("\nSample anomalies:")
  print(
      anomalies[[
          "sale_date",
          "city",
          "product_name",
          "units_sold",
          "rolling_7d_mean",
          "z_score",
          "anomaly_type",
      ]].head(10)
  )