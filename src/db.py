import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
  return psycopg2.connect(
      host=os.getenv("DB_HOST"),
      port=os.getenv("DB_PORT"),
      dbname=os.getenv("DB_NAME"),
      user=os.getenv("DB_USER"),
      password=os.getenv("DB_PASSWORD"),
  )


def fetch_dataframe(query: str) -> pd.DataFrame:
  conn = get_connection()
  try:
    return pd.read_sql(query, conn)
  finally:
    conn.close()