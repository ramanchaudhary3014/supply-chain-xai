# Predictive Supply Chain & Demand Anomaly Engine

An end-to-end relational analytics and decision-support system built with **Python**, **PostgreSQL**, **Pandas**, and **Streamlit** to detect demand anomalies, generate human-readable Explainable AI (XAI) attributions, and forecast 7-day store-product demand.

## Architecture & Modules

* **Database Layer (`src/db.py`, `src/seed_data.py`):** Connects to PostgreSQL via environment credentials (`.env`), manages `products`, `stores`, and `sales_log` tables, and seeds multi-store daily transactional time-series data with realistic seasonality and demand spikes/drops.
* **Anomaly Detection (`src/analytics.py`):** Computes leak-free past 7-day rolling mean and standard deviation per `(store_id, product_id)` series and flags `SPIKE` / `DROP` events using rolling Z-scores.
* **Explainable AI (`src/explainability.py`):** Quantifies percentage deviation from the 7-day baseline, compares against city-wide same-day averages, and generates plain-language explanations for each anomaly.
* **Demand Forecasting (`src/forecast.py`):** Projects 7-day forward demand using recent baseline averages adjusted by day-of-week seasonality multipliers.
* **Interactive Dashboard (`app.py`):** Streamlit UI featuring Z-score sensitivity tuning, city/product filters, KPI summaries, rolling trend comparisons, XAI anomaly logs, and 7-day demand forecasts.

## How to Run Locally

1. Create and activate a virtual environment, then install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt