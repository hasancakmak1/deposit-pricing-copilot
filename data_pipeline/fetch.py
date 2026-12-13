"""Fetch time series from the CBRT EVDS web service."""

import os

import pandas as pd
import requests
from dotenv import load_dotenv

BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
TIMEOUT_SECONDS = 30


def get_api_key() -> str:
    """Read the EVDS API key from the .env file."""
    load_dotenv()
    api_key = os.getenv("EVDS_API_KEY")
    if not api_key:
        raise RuntimeError(
            "EVDS_API_KEY is missing. Copy .env.example to .env and add your key."
        )
    return api_key


def build_url(code: str, start_date: str, end_date: str) -> str:
    """Build an EVDS request URL. Dates use the dd-mm-yyyy format."""
    return (
        f"{BASE_URL}series={code}"
        f"&startDate={start_date}&endDate={end_date}&type=json"
    )


def fetch_series(code: str, start_date: str, end_date: str, name: str) -> pd.DataFrame:
    """Download one series and return a table with 'date' and <name> columns."""
    url = build_url(code, start_date, end_date)
    response = requests.get(url, headers={"key": get_api_key()}, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()

    if response.text.lstrip().startswith("<"):
        raise RuntimeError(f"EVDS returned HTML instead of data for {code}. Check the URL.")

    items = response.json().get("items", [])
    if not items:
        return pd.DataFrame(columns=["date", name])

    value_column = code.replace(".", "_")
    df = pd.DataFrame(items)
    df = df[["Tarih", value_column]].rename(columns={"Tarih": "date", value_column: name})
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df[name] = pd.to_numeric(df[name], errors="coerce")
    return df


if __name__ == "__main__":
    from data_pipeline.series import SERIES

    df = fetch_series(SERIES["deposit_rate_3m"], "01-01-2026", "13-12-2026", "deposit_rate_3m")
    print(df.tail())
    print(df.dtypes)
    print("Rows:", len(df))