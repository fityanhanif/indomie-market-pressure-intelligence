"""Build dashboard-ready marts from staging and raw multi-source data."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
STAGING_DIR = ROOT / "data" / "staging"
MARTS_DIR = ROOT / "data" / "marts"
DASHBOARD_ASSETS = ROOT / "dashboard" / "assets"


def build_price_mart(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[
            "date", "platform", "median_price_per_pack", "min_price_per_pack", "max_price_per_pack",
            "product_count", "median_sold_count", "price_index"
        ])

    target = df[df["is_target_product"] == True].copy()
    target = target[target["price_per_pack"].notna()]
    # MVP sanity filter: remove bundle/parser outliers before calculating daily median.
    # This is not a final business rule. Document and revisit after manual QA.
    target = target[target["price_per_pack"].between(1500, 10000)]
    if target.empty:
        return pd.DataFrame(columns=[
            "date", "platform", "median_price_per_pack", "min_price_per_pack", "max_price_per_pack",
            "product_count", "median_sold_count", "price_index"
        ])

    target["date"] = pd.to_datetime(target["scrape_date"]).dt.date.astype(str)
    mart = target.groupby(["date", "platform"], as_index=False).agg(
        median_price_per_pack=("price_per_pack", "median"),
        min_price_per_pack=("price_per_pack", "min"),
        max_price_per_pack=("price_per_pack", "max"),
        product_count=("product_name", "count"),
        median_sold_count=("sold_count", "median"),
    )
    baseline = mart["median_price_per_pack"].iloc[0]
    mart["price_index"] = mart["median_price_per_pack"] / baseline * 100 if baseline else None
    return mart


def _latest(pattern: str) -> Path | None:
    files = sorted(ROOT.glob(pattern))
    return files[-1] if files else None


def read_latest_csv(pattern: str) -> pd.DataFrame:
    path = _latest(pattern)
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path)


def build_source_coverage() -> pd.DataFrame:
    status = read_latest_csv("data/raw/status/source_status_*.csv")
    if status.empty:
        return pd.DataFrame(columns=["source", "status", "rows", "output", "notes"])
    return status


def build_price_snapshot_history(cleaned: pd.DataFrame, mart: pd.DataFrame) -> pd.DataFrame:
    """Option D: maintain a real snapshot time-series across pipeline runs.

    This does not fabricate historical prices. Each execution appends/updates the current
    date/platform snapshot, so repeated scheduled/manual runs become a proper trend.
    """
    history_path = MARTS_DIR / "mart_price_snapshot_history.csv"
    if history_path.exists():
        history = pd.read_csv(history_path)
    else:
        history = pd.DataFrame()

    if mart.empty:
        return history

    target = cleaned.copy()
    if not target.empty and "is_target_product" in target.columns:
        target = target[target["is_target_product"] == True]
        target = target[target["price_per_pack"].notna()]
        target = target[target["price_per_pack"].between(1500, 10000)]

    snapshots = []
    for _, row in mart.iterrows():
        platform = row.get("platform")
        date = row.get("date")
        subset = target[(target.get("platform") == platform)] if not target.empty else pd.DataFrame()
        snapshots.append({
            "date": date,
            "platform": platform,
            "median_price_per_pack": row.get("median_price_per_pack"),
            "min_price_per_pack": row.get("min_price_per_pack"),
            "max_price_per_pack": row.get("max_price_per_pack"),
            "product_count": row.get("product_count"),
            "median_sold_count": row.get("median_sold_count"),
            "unique_sellers": int(subset["seller_name"].nunique()) if not subset.empty and "seller_name" in subset else 0,
            "unique_cities": int(subset["seller_city"].nunique()) if not subset.empty and "seller_city" in subset else 0,
            "p25_price_per_pack": float(subset["price_per_pack"].quantile(0.25)) if not subset.empty else None,
            "p75_price_per_pack": float(subset["price_per_pack"].quantile(0.75)) if not subset.empty else None,
        })
    current = pd.DataFrame(snapshots)
    combined = pd.concat([history, current], ignore_index=True) if not history.empty else current
    combined = combined.drop_duplicates(subset=["date", "platform"], keep="last")
    combined = combined.sort_values(["date", "platform"])
    if not combined.empty:
        first = combined.groupby("platform")["median_price_per_pack"].transform("first")
        combined["price_index"] = combined["median_price_per_pack"] / first * 100
    combined.to_csv(history_path, index=False, encoding="utf-8")
    combined.to_parquet(MARTS_DIR / "mart_price_snapshot_history.parquet", index=False)
    return combined


def build_macro_payload() -> dict:
    bps = read_latest_csv("data/raw/bps/bps_inflation_release_*.csv")
    bi = read_latest_csv("data/raw/bi/bi_reference_rates_*.csv")
    idx = read_latest_csv("data/raw/idx/icbp_yfinance_*.csv")
    brand = read_latest_csv("data/raw/brand/indomie_official_products_*.csv")
    social = read_latest_csv("data/raw/social/youtube_mentions_*.csv")
    social_discovery = read_latest_csv("data/raw/social/social_platform_discovery_*.csv")
    social_loggedin = read_latest_csv("data/raw/social/social_loggedin_browser_*.csv")
    social_platforms = pd.concat([social_discovery, social_loggedin], ignore_index=True, sort=False) if not social_discovery.empty or not social_loggedin.empty else pd.DataFrame()

    latest_jisdor = None
    latest_bi_rate = None
    if not bi.empty:
        j = bi[bi["indicator"] == "JISDOR USD/IDR"]
        r = bi[bi["indicator"] == "BI-Rate"]
        latest_jisdor = j.iloc[0].to_dict() if not j.empty else None
        latest_bi_rate = r.iloc[0].to_dict() if not r.empty else None

    latest_icbp_close = None
    revenue_2025 = None
    if not idx.empty:
        close = idx[(idx["dataset"] == "price") & (idx["metric"] == "close")]
        if not close.empty:
            latest_icbp_close = close.iloc[-1].to_dict()
        rev = idx[(idx["dataset"] == "financials") & (idx["metric"] == "Total Revenue") & (idx["period"] == "2025-12-31")]
        if not rev.empty:
            revenue_2025 = rev.iloc[0].to_dict()

    return {
        "bps": bps.to_dict(orient="records"),
        "latest_jisdor": latest_jisdor,
        "latest_bi_rate": latest_bi_rate,
        "latest_icbp_close": latest_icbp_close,
        "icbp_revenue_2025": revenue_2025,
        "official_product_count": int(len(brand)),
        "youtube_records": int(len(social)),
        "youtube_video_records": int((social.get("record_type", pd.Series(dtype=str)) == "video").sum()) if not social.empty else 0,
        "youtube_comment_records": int((social.get("record_type", pd.Series(dtype=str)) == "comment").sum()) if not social.empty else 0,
        "additional_social_records": int(len(social_platforms)),
        "additional_social_by_platform": social_platforms["platform"].value_counts().to_dict() if not social_platforms.empty and "platform" in social_platforms else {},
        "additional_social_by_label": social_platforms["sentiment_label"].value_counts().to_dict() if not social_platforms.empty and "sentiment_label" in social_platforms else {},
    }




def _json_safe(obj):
    """Recursively convert pandas/numpy NaN/Inf values to None for strict browser JSON."""
    import math
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, tuple):
        return [_json_safe(v) for v in obj]
    try:
        if pd.isna(obj):
            return None
    except Exception:
        pass
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj

def _clip(value: float, low: float = 0.0, high: float = 100.0) -> float:
    try:
        if pd.isna(value):
            return 0.0
        return float(max(low, min(high, value)))
    except Exception:
        return 0.0


def _month_add(month: str, n: int) -> str:
    dt = pd.Period(month, freq="M") + n
    return str(dt)


def build_consumer_pain_index(price_history: pd.DataFrame, macro_payload: dict) -> tuple[pd.DataFrame, dict]:
    """Build a transparent current Consumer Pain Index plus macro-led 3-month outlook.

    Important: this does not forecast historical Indomie prices. Marketplace price is a real
    current snapshot. Social is a current public/visible-discussion sample. The forward outlook
    is driven only by 5-year macro/input-cost proxy trend until repeated marketplace/social
    snapshots are available.
    """
    social_rows = []
    for pattern in [
        "data/raw/social/youtube_mentions_*.csv",
        "data/raw/social/social_platform_discovery_*.csv",
        "data/raw/social/social_loggedin_browser_*.csv",
    ]:
        df = read_latest_csv(pattern)
        if not df.empty:
            social_rows.append(df)
    social = pd.concat(social_rows, ignore_index=True, sort=False) if social_rows else pd.DataFrame()
    social_total = int(len(social))
    price_pain_count = int((social.get("sentiment_label", pd.Series(dtype=str)) == "price_pain").sum()) if not social.empty else 0
    social_price_pain_ratio = (price_pain_count / social_total) if social_total else 0.0
    social_score = _clip(social_price_pain_ratio * 100)

    latest_price = price_history.iloc[-1].to_dict() if not price_history.empty else {}
    median_price = float(latest_price.get("median_price_per_pack") or 0)
    price_index = float(latest_price.get("price_index") or 100)
    # Rp3,000 is treated as a low-pressure floor, Rp5,000 as the psychological single-pack threshold.
    price_score = _clip((median_price - 3000) / (5000 - 3000) * 100)

    historical_macro = read_latest_csv("data/marts/mart_historical_macro_timeseries_5y.csv")
    pressure_tickers = ["IDR=X", "ZW=F", "CL=F"]
    latest_macro_records = []
    macro_pressure_index = 100.0
    macro_score = 50.0
    forecast_records = []
    if not historical_macro.empty:
        pressure = historical_macro[historical_macro["ticker"].isin(pressure_tickers)].copy()
        pressure["index_100_start"] = pd.to_numeric(pressure["index_100_start"], errors="coerce")
        latest_macro = pressure.sort_values(["ticker", "month"]).groupby("ticker").tail(1)
        latest_macro_records = latest_macro.to_dict(orient="records")
        if not latest_macro.empty:
            macro_pressure_index = float(latest_macro["index_100_start"].mean())
            # Index 100 = start baseline. 90-130 range becomes 0-100 risk scale.
            macro_score = _clip((macro_pressure_index - 90) / (130 - 90) * 100)

        monthly = pressure.groupby("month", as_index=False).agg(macro_pressure_index=("index_100_start", "mean"))
        monthly = monthly.sort_values("month").dropna(subset=["macro_pressure_index"])
        recent = monthly.tail(18).copy()
        if len(recent) >= 3:
            import numpy as np
            x = np.arange(len(recent), dtype=float)
            y = recent["macro_pressure_index"].astype(float).to_numpy()
            slope, intercept = np.polyfit(x, y, 1)
            last_month = recent["month"].iloc[-1]
            for step in range(1, 4):
                pred_macro = float(intercept + slope * (len(recent) - 1 + step))
                pred_macro_score = _clip((pred_macro - 90) / (130 - 90) * 100)
                # Marketplace/social are held constant until repeated snapshots exist.
                pred_cpi = round(0.35 * price_score + 0.35 * social_score + 0.30 * pred_macro_score, 1)
                forecast_records.append({
                    "month": _month_add(last_month, step),
                    "forecast_type": "macro_led_risk_outlook",
                    "macro_pressure_index_forecast": round(pred_macro, 2),
                    "consumer_pain_index_forecast": pred_cpi,
                    "risk_level": "High" if pred_cpi >= 70 else "Medium" if pred_cpi >= 40 else "Low",
                    "note": "Forecast uses 5-year macro/input-cost proxy trend; marketplace and social inputs are held constant until repeated snapshots are available.",
                })

    cpi = round(0.35 * price_score + 0.35 * social_score + 0.30 * macro_score, 1)
    risk_level = "High" if cpi >= 70 else "Medium" if cpi >= 40 else "Low"
    mart = pd.DataFrame([{
        "date": latest_price.get("date"),
        "platform": latest_price.get("platform"),
        "median_price_per_pack": median_price,
        "price_index": price_index,
        "price_score": round(price_score, 1),
        "social_records": social_total,
        "social_price_pain_count": price_pain_count,
        "social_price_pain_ratio": round(social_price_pain_ratio, 4),
        "social_score": round(social_score, 1),
        "macro_pressure_index": round(macro_pressure_index, 2),
        "macro_score": round(macro_score, 1),
        "consumer_pain_index": cpi,
        "risk_level": risk_level,
        "method_note": "CPI = 35% marketplace price threshold score + 35% social price-pain share + 30% macro/input-cost pressure score. Historical product prices are not backfilled.",
    }])
    payload = {
        "project": "Indomie Affordability Index",
        "mart": "mart_consumer_pain_index",
        "current": mart.to_dict(orient="records")[0] if not mart.empty else {},
        "forecast": forecast_records,
        "latest_macro_proxy_records": latest_macro_records,
        "methodology": {
            "price_score": "Rp3,000 per pack = low pressure; Rp5,000 per pack = psychological affordability threshold.",
            "social_score": "Share of public/visible social rows labelled price_pain by lightweight keyword triage.",
            "macro_score": "Average latest index_100_start across USD/IDR, wheat futures, and crude oil futures, scaled from 90-130 to 0-100.",
            "forecast_caveat": "3-month outlook is macro-led. Direct Indomie marketplace price forecasting activates only after repeated real price snapshots are collected.",
        },
    }
    return mart, payload

def main() -> None:
    MARTS_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_ASSETS.mkdir(parents=True, exist_ok=True)
    stg_path = STAGING_DIR / "ecommerce_products_cleaned.parquet"
    if not stg_path.exists():
        raise FileNotFoundError(f"Missing staging file: {stg_path}")

    df = pd.read_parquet(stg_path)
    mart = build_price_mart(df)
    mart.to_parquet(MARTS_DIR / "mart_price_index.parquet", index=False)
    mart.to_csv(MARTS_DIR / "mart_price_index.csv", index=False, encoding="utf-8")

    coverage = build_source_coverage()
    coverage.to_csv(MARTS_DIR / "mart_source_coverage.csv", index=False, encoding="utf-8")

    price_history = build_price_snapshot_history(df, mart)
    with open(DASHBOARD_ASSETS / "price_timeseries.json", "w", encoding="utf-8") as f:
        json.dump(_json_safe({
            "project": "Indomie Affordability Index",
            "mart": "mart_price_snapshot_history",
            "records": price_history.to_dict(orient="records"),
            "notes": "Real snapshot history. Trend length grows when the pipeline is run repeatedly; no synthetic historical prices are inserted.",
        }), f, ensure_ascii=False, indent=2, default=str, allow_nan=False)

    macro_payload = build_macro_payload()
    historical_macro = read_latest_csv("data/marts/mart_historical_macro_timeseries_5y.csv")
    if not historical_macro.empty:
        macro_payload["historical_macro_timeseries_5y"] = {
            "records": historical_macro.to_dict(orient="records"),
            "record_count": int(len(historical_macro)),
            "month_min": str(historical_macro["month"].min()),
            "month_max": str(historical_macro["month"].max()),
            "note": "Real 5-year historical proxy series: ICBP.JK, USD/IDR, wheat futures, and crude oil futures. Marketplace product prices are not historically backfilled.",
        }
    with open(DASHBOARD_ASSETS / "macro_context.json", "w", encoding="utf-8") as f:
        json.dump(_json_safe(macro_payload), f, ensure_ascii=False, indent=2, default=str, allow_nan=False)

    payload = {
        "project": "Indomie Affordability Index",
        "mart": "mart_price_index",
        "records": mart.to_dict(orient="records"),
        "source_coverage": coverage.to_dict(orient="records"),
        "price_timeseries": price_history.to_dict(orient="records"),
        "macro_context": macro_payload,
    }
    cpi_mart, cpi_payload = build_consumer_pain_index(price_history, macro_payload)
    cpi_mart.to_csv(MARTS_DIR / "mart_consumer_pain_index.csv", index=False, encoding="utf-8")
    cpi_mart.to_parquet(MARTS_DIR / "mart_consumer_pain_index.parquet", index=False)
    with open(DASHBOARD_ASSETS / "consumer_pain_index.json", "w", encoding="utf-8") as f:
        json.dump(_json_safe(cpi_payload), f, ensure_ascii=False, indent=2, default=str, allow_nan=False)
    payload["consumer_pain_index"] = cpi_payload

    with open(DASHBOARD_ASSETS / "price_summary.json", "w", encoding="utf-8") as f:
        json.dump(_json_safe(payload), f, ensure_ascii=False, indent=2, default=str, allow_nan=False)
    print(f"Saved mart rows={len(mart)}, source_coverage_rows={len(coverage)}, cpi_rows={len(cpi_mart)}, and dashboard JSON")


if __name__ == "__main__":
    main()
