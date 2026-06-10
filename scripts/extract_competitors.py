"""Extract competitor instant-noodle marketplace snapshots from Tokopedia.

Real-data only: uses tokopaedi search results and records failures in a manifest.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
import argparse
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "competitors"
STATUS_DIR = ROOT / "data" / "raw" / "status"
RAW_COLUMNS = [
    "scrape_date", "platform", "brand_query", "source_query", "product_name",
    "seller_name", "seller_city", "price_text", "price", "original_price",
    "discount_rate", "sold_count", "rating", "review_count", "product_url",
]

KEYWORDS = {
    "Mie Sedaap": ["mie sedaap goreng", "mie sedaap goreng isi 5", "mie sedaap goreng isi 40"],
    "Sarimi": ["sarimi goreng", "sarimi isi 2 goreng", "sarimi goreng isi 40"],
    "Supermi": ["supermi goreng", "supermi mie goreng", "supermi goreng isi 40"],
    "Gaga": ["gaga mie goreng", "gaga 100 mie goreng", "mie gaga goreng"],
    "Lemonilo": ["lemonilo mie goreng", "lemonilo goreng isi 5", "lemonilo mie goreng dus"],
}


def _safe_get(obj: Any, attr: str, default=None):
    try:
        value = getattr(obj, attr)
        return default if value is None else value
    except Exception:
        return default


def _normalise_key(value: object) -> str:
    return " ".join(str(value or "").lower().split())


def dedupe_rows(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    out["_url_key"] = out["product_url"].fillna("").map(_normalise_key)
    out["_fallback_key"] = (
        out["product_name"].fillna("").map(_normalise_key)
        + "|" + out["seller_name"].fillna("").map(_normalise_key)
        + "|" + out["seller_city"].fillna("").map(_normalise_key)
        + "|" + out["price"].astype(str)
    )
    out["_dedupe_key"] = out["_url_key"].where(out["_url_key"].str.len() > 8, out["_fallback_key"])
    out = out.drop_duplicates("_dedupe_key", keep="first")
    return out.drop(columns=["_url_key", "_fallback_key", "_dedupe_key"])


def extract(max_result: int = 40) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    scrape_date = datetime.now().strftime("%Y-%m-%d")
    rows: list[dict[str, Any]] = []
    manifest: list[dict[str, Any]] = []
    try:
        from tokopaedi.search import search  # type: ignore
    except Exception as exc:
        return pd.DataFrame(columns=RAW_COLUMNS), [{
            "scrape_date": scrape_date, "source": "Tokopedia", "brand": "ALL",
            "query": "ALL", "status": "blocked", "rows_returned": 0,
            "notes": f"tokopaedi import failed: {exc}",
        }]

    for brand, queries in KEYWORDS.items():
        for query in queries:
            count = 0
            try:
                products = search(keyword=query, max_result=max_result)
            except Exception as exc:
                manifest.append({
                    "scrape_date": scrape_date, "source": "Tokopedia", "brand": brand,
                    "query": query, "status": "error", "rows_returned": 0,
                    "notes": f"{type(exc).__name__}: {exc}",
                })
                continue
            for p in products or []:
                shop = _safe_get(p, "shop", None)
                rows.append({
                    "scrape_date": scrape_date,
                    "platform": "Tokopedia",
                    "brand_query": brand,
                    "source_query": query,
                    "product_name": _safe_get(p, "product_name", ""),
                    "seller_name": _safe_get(shop, "name", "") if shop else "",
                    "seller_city": _safe_get(shop, "city", "") if shop else "",
                    "price_text": _safe_get(p, "price_text", ""),
                    "price": _safe_get(p, "price", None) or _safe_get(p, "price_original", None),
                    "original_price": _safe_get(p, "price_original", None),
                    "discount_rate": _safe_get(p, "discount_percentage", None),
                    "sold_count": _safe_get(p, "sold_count", None),
                    "rating": _safe_get(p, "rating", None),
                    "review_count": _safe_get(p, "review_count", None),
                    "product_url": _safe_get(p, "url", ""),
                })
                count += 1
            manifest.append({
                "scrape_date": scrape_date, "source": "Tokopedia", "brand": brand,
                "query": query, "status": "ok" if count else "empty",
                "rows_returned": count, "notes": f"max_result={max_result}",
            })
    df = pd.DataFrame(rows, columns=RAW_COLUMNS)
    before = len(df)
    df = dedupe_rows(df)
    manifest.append({
        "scrape_date": scrape_date, "source": "Tokopedia", "brand": "ALL",
        "query": "DEDUPLICATION", "status": "ok", "rows_returned": len(df),
        "notes": f"raw_before_dedupe={before}; duplicates_removed={before-len(df)}",
    })
    return df, manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-result", type=int, default=40)
    args = parser.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    df, manifest = extract(args.max_result)
    out = RAW_DIR / f"competitor_tokopedia_{stamp}.csv"
    manifest_out = STATUS_DIR / f"competitor_tokopedia_manifest_{stamp}.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    pd.DataFrame(manifest).to_csv(manifest_out, index=False, encoding="utf-8")
    print(f"Saved competitor raw data: {out} rows={len(df)}")
    print(f"Saved competitor manifest: {manifest_out} rows={len(manifest)}")


if __name__ == "__main__":
    main()
