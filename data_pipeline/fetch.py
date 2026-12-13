"""Fetch time series from the CBRT EVDS web service."""

import os
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests
from dotenv import load_dotenv

BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
TIMEOUT_SECONDS = 30
DATE_FORMAT = "%d-%m-%Y"
PAUSE_SECONDS = 0.5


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


def split_date_range(start_date: str, end_date: str) -> list[tuple[str, str]]:
    """Split a date range into chunks of at most one calendar year.

    EVDS returns at most 1000 observations per request. A calendar year has
    at most 366 observations, so yearly chunks are always safe.
    """
    start = datetime.strptime(start_date, DATE_FORMAT).date()
    end = datetime.strptime(end_date, DATE_FORMAT).date()
    if start > end:
        raise ValueError(f"start_date ({start_date}) is after end_date ({end_date}).")

    chunks = []
    chunk_start = start
    while chunk_start <= end:
        chunk_end = min(date(chunk_start.year, 12, 31), end)
        chunks.append((chunk_start.strftime(DATE_FORMAT), chunk_end.strftime(DATE_FORMAT)))
        chunk_start = chunk_end + timedelta(days=1)
    return chunks


def _fetch_chunk(code: str, start_date: str, end_date: str, name: str) -> pd.DataFrame:
    """Download one series for a short date range (a single request)."""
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
    df["date"] = pd.to_datetime(df["date"], format=DATE_FORMAT)
    df[name] = pd.to_numeric(df[name], errors="coerce")
    return df


def fetch_series(code: str, start_date: str, end_date: str, name: str) -> pd.DataFrame:
    """Download one series for any date range, using one request per year."""
    parts = []
    for chunk_start, chunk_end in split_date_range(start_date, end_date):
        parts.append(_fetch_chunk(code, chunk_start, chunk_end, name))
        time.sleep(PAUSE_SECONDS)

    parts = [part for part in parts if not part.empty]
    if not parts:
        return pd.DataFrame(columns=["date", name])

    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(subset="date").sort_values("date").reset_index(drop=True)
    return df


if __name__ == "__main__":
    from data_pipeline.series import SERIES

    df = fetch_series(SERIES["deposit_rate_3m"], "01-01-2002", "13-12-2026", "deposit_rate_3m")
    print(df.head())
    print(df.tail())
    print(df.dtypes)
    print("Rows:", len(df))