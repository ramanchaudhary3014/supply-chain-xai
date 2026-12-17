from src.db import fetch_dataframe

query = """
SELECT 
    s.city,
    SUM(sl.units_sold * p.unit_price) AS city_revenue
FROM sales_log sl
JOIN products p ON sl.product_id = p.product_id
JOIN stores s ON sl.store_id = s.store_id
GROUP BY s.city
HAVING SUM(sl.units_sold * p.unit_price) > 5000
ORDER BY city_revenue DESC;
"""

df = fetch_dataframe(query)
print(df)