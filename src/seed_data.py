from datetime import date, timedelta
import random
from src.db import get_connection


def seed_sales_log(days: int = 90, seed: int = 42):
  rng = random.Random(seed)
  conn = get_connection()
  cur = conn.cursor()

  try:
    cur.execute("SELECT product_id, product_name, category FROM products;")
    products = cur.fetchall()

    cur.execute("SELECT store_id, store_name, city FROM stores;")
    stores = cur.fetchall()

    if not products or not stores:
      raise ValueError("products ya stores table khali hai. Pehle unme data rakho.")

    # Pichhle `days` ka date range (kal tak ya aaj tak)
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    # Existing (product_id, store_id, sale_date) pairs fetch karo taaki duplicates na banein
    cur.execute("SELECT product_id, store_id, sale_date FROM sales_log;")
    existing = set(cur.fetchall())

    rows_to_insert = []
    current_date = start_date

    while current_date <= end_date:
      is_weekend = current_date.weekday() >= 5  # Sat/Sun

      for product_id, product_name, category in products:
        # Category ke hisaab se realistic daily baseline
        base_units = 14 if category == "Grocery" else 7
        if is_weekend:
          base_units = int(base_units * 1.25)

        for store_id, store_name, city in stores:
          key = (product_id, store_id, current_date)
          if key in existing:
            continue

          # Normal daily variation
          units = max(1, int(rng.gauss(mu=base_units, sigma=2.2)))

          # Intentional anomalies (spikes & drops) taaki anomaly detection test ho sake
          anomaly_roll = rng.random()
          if anomaly_roll < 0.03:
            # Demand spike (e.g., flash deal / local surge)
            units = int(units * rng.uniform(2.3, 3.2))
          elif anomaly_roll > 0.975:
            # Demand drop (e.g., stock constraint / sudden dip)
            units = max(1, int(units * 0.15))

          rows_to_insert.append((product_id, store_id, units, current_date))
          existing.add(key)

      current_date += timedelta(days=1)

    if rows_to_insert:
      insert_query = """
                INSERT INTO sales_log (product_id, store_id, units_sold, sale_date)
                VALUES (%s, %s, %s, %s);
            """
      cur.executemany(insert_query, rows_to_insert)

    conn.commit()
    cur.execute("SELECT COUNT(*), MIN(sale_date), MAX(sale_date) FROM sales_log;")
    total_rows, min_dt, max_dt = cur.fetchone()
    print(f"Naye rows insert hue: {len(rows_to_insert)}")
    print(f"Total sales_log rows: {total_rows} | Date range: {min_dt} se {max_dt}")

  except Exception as e:
    conn.rollback()
    raise e
  finally:
    cur.close()
    conn.close()


if __name__ == "__main__":
  seed_sales_log(days=90)