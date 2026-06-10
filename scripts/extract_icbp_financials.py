"""Extract ICBP financial statement metrics via Yahoo Finance/yfinance.

This is a public market-data proxy. It is not an audited annual-report parser; the
source and limitation are kept in the output for transparency.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "icbp"
STAGING_DIR = ROOT / "data" / "staging"


def _get(statement: pd.DataFrame, names: list[str], col) -> float | None:
    for name in names:
        if name in statement.index:
            value = statement.loc[name, col]
            if pd.notna(value):
                return float(value)
    return None


def extract() -> pd.DataFrame:
    import yfinance as yf  # type: ignore

    ticker = yf.Ticker("ICBP.JK")
    stmt = ticker.financials
    rows = []
    scrape_date = datetime.now().strftime("%Y-%m-%d")
    if stmt is None or stmt.empty:
        return pd.DataFrame(columns=[
            "scrape_date", "period", "revenue", "cogs", "gross_profit", "gross_margin",
            "operating_profit", "operating_margin", "net_profit", "net_margin",
            "cogs_ratio", "source", "source_url", "note",
        ])
    for col in stmt.columns:
        revenue = _get(stmt, ["Total Revenue", "Operating Revenue"], col)
        cogs = _get(stmt, ["Cost Of Revenue", "Cost of Revenue"], col)
        gross_profit = _get(stmt, ["Gross Profit"], col)
        operating_profit = _get(stmt, ["Operating Income", "Operating Income or Loss"], col)
        net_profit = _get(stmt, ["Net Income", "Net Income Common Stockholders"], col)
        if revenue is None:
            continue
        rows.append({
            "scrape_date": scrape_date,
            "period": pd.Timestamp(col).date().isoformat(),
            "revenue": revenue,
            "cogs": cogs,
            "gross_profit": gross_profit,
            "gross_margin": gross_profit / revenue if gross_profit is not None and revenue else None,
            "operating_profit": operating_profit,
            "operating_margin": operating_profit / revenue if operating_profit is not None and revenue else None,
            "net_profit": net_profit,
            "net_margin": net_profit / revenue if net_profit is not None and revenue else None,
            "cogs_ratio": cogs / revenue if cogs is not None and revenue else None,
            "source": "Yahoo Finance via yfinance",
            "source_url": "https://finance.yahoo.com/quote/ICBP.JK/financials/",
            "note": "Public financial-statement feed; use audited annual report for final investor-grade analysis.",
        })
    return pd.DataFrame(rows).sort_values("period")


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    df = extract()
    raw_out = RAW_DIR / f"icbp_financials_yfinance_{stamp}.csv"
    stg_out = STAGING_DIR / "icbp_financials_cleaned.csv"
    df.to_csv(raw_out, index=False, encoding="utf-8")
    df.to_csv(stg_out, index=False, encoding="utf-8")
    print(f"Saved ICBP financials: {raw_out} rows={len(df)}")
    print(f"Saved cleaned ICBP financials: {stg_out}")
    if not df.empty:
        print(df[["period", "revenue", "cogs_ratio", "gross_margin", "operating_margin", "net_margin"]].to_string(index=False))


if __name__ == "__main__":
    main()
