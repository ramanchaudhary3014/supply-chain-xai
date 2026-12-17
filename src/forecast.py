from datetime import timedelta
import numpy as np
import pandas as pd
from src.analytics import load_sales_timeseries


def forecast_next_days(
    df: pd.DataFrame, horizon_days: int = 7
) -> pd.DataFrame:
  data = df.copy()
  data["sale_date"] = pd.to_datetime(data["sale_date"])
  data["dow"] = data["sale_date"].dt.day_of_week  # 0=Mon .. 6=Sun

  max_date = data["sale_date"].max()
  forecasts = []

  group_cols = ["store_id", "store_name", "city", "product_id", "product_name"]

  for keys, grp in data.groupby(group_cols):
    store_id, store_name, city, product_id, product_name = keys
    grp = grp.sort_values("sale_date")

    # Overall recent baseline (last 28 days mean) aur day-of-week multiplier
    recent_28d = grp[grp["sale_date"] > (max_date - timedelta(days=28))]
    overall_mean = (
        recent_28d["units_sold"].mean()
        if not recent_28d.empty
        else grp["units_sold"].mean()
    )
    overall_mean = max(1.0, float(overall_mean))

    dow_means = grp.groupby("dow")["units_sold"].mean()
    grp_overall = max(1.0, float(grp["units_sold"].mean()))

    for step in range(1, horizon_days + 1):
      target_date = max_date + timedelta(days=step)
      target_dow = target_date.day_of_week

      # Seasonality factor clamped between 0.75 and 1.35 taaki extreme na ho
      dow_factor = float(dow_means.get(target_dow, grp_overall)) / grp_overall
      dow_factor = float(np.clip(dow_factor, 0.75, 1.35))

      pred_units = max(1, int(round(overall_mean * dow_factor)))

      forecasts.append({
          "forecast_date": target_date.date(),
          "day_name": target_date.strftime("%a"),
          "city": city,
          "store_name": store_name,
          "product_name": product_name,
          "baseline_28d_avg": round(overall_mean, 2),
          "dow_factor": round(dow_factor, 2),
          "predicted_units": pred_units,
      })

  return pd.DataFrame(forecasts)


if __name__ == "__main__":
  raw_df = load_sales_timeseries()
  fc_df = forecast_next_days(raw_df, horizon_days=7)

  print(f"Total forecast rows generated: {len(fc_df)}")
  print("\nSample 7-day forecast (first 12 rows):")
  print(fc_df.head(12).to_string(index=False))