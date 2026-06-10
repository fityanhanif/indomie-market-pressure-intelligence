"""Extract 5-year historical time-series for the Indomie affordability blueprint.

Important data-integrity rule:
- Marketplace listing history is NOT backfilled because Tokopedia/Shopee historical
  product prices are not available from the current public extraction path.
- This script adds real historical proxy series that are available backward in time:
  ICBP.JK share price, USD/IDR, wheat futures, and crude oil futures.
- These series support the macro/input-cost pressure story around Indomie/ICBP,
  while the marketplace price remains a real observed snapshot that grows forward
  through repeated runs.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "historical"
MARTS = ROOT / "data" / "marts"
ASSETS = ROOT / "dashboard" / "assets"
TODAY = datetime.now().strftime("%Y-%m-%d")
STAMP = datetime.now().strftime("%Y%m%d")
HORIZON_YEARS = 5

SERIES = {
    "ICBP.JK": {
        "source": "Yahoo Finance",
        "series_name": "ICBP share price",
        "unit": "IDR/share",
        "role": "company_market_context",
        "notes": "Public market proxy for ICBP investor valuation and company context.",
    },
    "IDR=X": {
        "source": "Yahoo Finance",
        "series_name": "USD/IDR exchange rate",
        "unit": "IDR per USD",
        "role": "macro_currency_pressure",
        "notes": "Rupiah depreciation can pressure imported input costs.",
    },
    "ZW=F": {
        "source": "Yahoo Finance",
        "series_name": "Wheat futures",
        "unit": "US cents/bushel",
        "role": "input_cost_proxy",
        "notes": "Wheat is a key upstream commodity proxy for instant noodle flour costs.",
    },
    "CL=F": {
        "source": "Yahoo Finance",
        "series_name": "WTI crude oil futures",
        "unit": "USD/barrel",
        "role": "logistics_energy_proxy",
        "notes": "Oil is a broad proxy for energy/logistics pressure.",
    },
}


def _download_series(ticker: str, meta: dict[str, str]) -> pd.DataFrame:
    import yfinance as yf  # type: ignore

    hist = yf.Ticker(ticker).history(period=f"{HORIZON_YEARS}y", interval="1d")
    if hist.empty:
        return pd.DataFrame()
    hist = hist.reset_index()
    date_col = "Date" if "Date" in hist.columns else hist.columns[0]
    out = pd.DataFrame({
        "scrape_date": TODAY,
        "date": pd.to_datetime(hist[date_col]).dt.date.astype(str),
        "ticker": ticker,
        "source": meta["source"],
        "series_name": meta["series_name"],
        "role": meta["role"],
        "open": pd.to_numeric(hist.get("Open"), errors="coerce"),
        "high": pd.to_numeric(hist.get("High"), errors="coerce"),
        "low": pd.to_numeric(hist.get("Low"), errors="coerce"),
        "close": pd.to_numeric(hist.get("Close"), errors="coerce"),
        "volume": pd.to_numeric(hist.get("Volume"), errors="coerce"),
        "unit": meta["unit"],
        "notes": meta["notes"],
    })
    return out.dropna(subset=["date", "close"])


def extract_daily() -> pd.DataFrame:
    frames = []
    errors: list[dict[str, Any]] = []
    for ticker, meta in SERIES.items():
        try:
            df = _download_series(ticker, meta)
            if df.empty:
                errors.append({"ticker": ticker, "status": "empty", "notes": "No historical rows returned"})
            else:
                frames.append(df)
        except Exception as exc:
            errors.append({"ticker": ticker, "status": "error", "notes": f"{type(exc).__name__}: {exc}"})
    daily = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if errors:
        err_path = RAW / f"historical_errors_{STAMP}.csv"
        pd.DataFrame(errors).to_csv(err_path, index=False, encoding="utf-8")
    return daily


def build_monthly(daily: pd.DataFrame) -> pd.DataFrame:
    if daily.empty:
        return pd.DataFrame(columns=[
            "month", "ticker", "series_name", "role", "source", "unit",
            "avg_close", "min_close", "max_close", "last_close", "trading_days",
            "mom_pct", "yoy_pct", "index_100_start",
        ])
    df = daily.copy()
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)
    monthly = df.groupby(["month", "ticker", "series_name", "role", "source", "unit"], as_index=False).agg(
        avg_close=("close", "mean"),
        min_close=("close", "min"),
        max_close=("close", "max"),
        last_close=("close", "last"),
        trading_days=("date", "count"),
    )
    monthly = monthly.sort_values(["ticker", "month"])
    monthly["mom_pct"] = monthly.groupby("ticker")["last_close"].pct_change() * 100
    monthly["yoy_pct"] = monthly.groupby("ticker")["last_close"].pct_change(12) * 100
    first = monthly.groupby("ticker")["last_close"].transform("first")
    monthly["index_100_start"] = monthly["last_close"] / first * 100
    return monthly


def write_payload(daily: pd.DataFrame, monthly: pd.DataFrame) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    payload = {
        "project": "Indomie Affordability Index",
        "horizon_years": HORIZON_YEARS,
        "generated_at": TODAY,
        "data_integrity_note": (
            "Historical marketplace product prices are not backfilled. This payload contains real "
            "5-year historical proxy series for macro/input-cost/company context, while marketplace "
            "prices remain observed snapshots only."
        ),
        "series": list(SERIES.values()),
        "daily_record_count": int(len(daily)),
        "monthly_record_count": int(len(monthly)),
        "date_min": str(daily["date"].min()) if not daily.empty else None,
        "date_max": str(daily["date"].max()) if not daily.empty else None,
        "monthly_records": monthly.to_dict(orient="records"),
    }
    with open(ASSETS / "historical_macro_timeseries.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    MARTS.mkdir(parents=True, exist_ok=True)
    daily = extract_daily()
    daily_path = RAW / f"historical_market_proxies_daily_{STAMP}.csv"
    daily.to_csv(daily_path, index=False, encoding="utf-8")
    monthly = build_monthly(daily)
    monthly_path = MARTS / "mart_historical_macro_timeseries_5y.csv"
    monthly.to_csv(monthly_path, index=False, encoding="utf-8")
    monthly.to_parquet(MARTS / "mart_historical_macro_timeseries_5y.parquet", index=False)
    write_payload(daily, monthly)
    print(
        "Saved historical time-series:",
        f"daily_rows={len(daily)}",
        f"monthly_rows={len(monthly)}",
        f"date_min={daily['date'].min() if not daily.empty else None}",
        f"date_max={daily['date'].max() if not daily.empty else None}",
    )


if __name__ == "__main__":
    main()
