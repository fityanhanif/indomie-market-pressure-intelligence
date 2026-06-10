"""Extract public e-commerce listings for Indomie Affordability Index.

Expanded blueprint-aligned behavior:
- Keep the core unit of analysis on Indomie/ICBP affordability.
- Query Tokopedia with a wider keyword set so the marketplace sample is less thin.
- Deduplicate repeated marketplace results by URL/name/seller/price.
- Save a run manifest so portfolio readers can see what was attempted.
- If extraction fails, write an empty CSV with the expected schema so downstream scripts remain predictable.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
STATUS_DIR = RAW_DIR / "status"
RAW_COLUMNS = [
    "scrape_date", "platform", "source_query", "product_name", "seller_name", "seller_city",
    "price_text", "price", "original_price", "discount_rate", "sold_count",
    "rating", "review_count", "product_url"
]

# Option A: broader marketplace coverage while staying inside the Indomie / ICBP blueprint.
# Competitor terms are intentionally not included here because the current dashboard question is
# Indomie affordability, not cross-brand benchmarking.
KEYWORDS = [
    "indomie goreng",
    "indomie goreng original",
    "indomie mie goreng",
    "indomie goreng spesial",
    "indomie goreng jumbo",
    "indomie goreng jumbo ayam panggang",
    "indomie goreng pedas",
    "indomie goreng hot spicy",
    "indomie goreng rendang",
    "indomie goreng aceh",
    "indomie goreng cabe ijo",
    "indomie goreng sambal matah",
    "indomie goreng iga penyet",
    "indomie goreng cakalang",
    "indomie goreng 1 dus",
    "indomie goreng isi 40",
    "indomie goreng karton",
    "indomie goreng dus",
    "indomie goreng 5 pcs",
    "indomie goreng 10 pcs",
    "indomie goreng 1 pcs",
    "indomie per bungkus",
    "indomie official goreng",
    "indomie goreng murah",
    "mie instan indomie goreng",
]


def _safe_get(obj: Any, attr: str, default=None):
    try:
        value = getattr(obj, attr)
        return default if value is None else value
    except Exception:
        return default


def _normalise_key(value: object) -> str:
    return " ".join(str(value or "").lower().split())


def dedupe_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Remove repeat results returned by overlapping Tokopedia keyword searches."""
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
    # Prefer URL when available; otherwise use a conservative fallback key.
    out["_dedupe_key"] = out["_url_key"].where(out["_url_key"].str.len() > 8, out["_fallback_key"])
    out = out.drop_duplicates("_dedupe_key", keep="first")
    return out.drop(columns=["_url_key", "_fallback_key", "_dedupe_key"])


def extract_tokopedia(max_result: int = 60, keywords: list[str] | None = None) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    manifest: list[dict[str, Any]] = []
    scrape_date = datetime.now().strftime("%Y-%m-%d")
    keywords = keywords or KEYWORDS
    try:
        from tokopaedi.search import search  # type: ignore
    except Exception as exc:
        print(f"tokopaedi not available: {exc}")
        return pd.DataFrame(columns=RAW_COLUMNS), [{
            "scrape_date": scrape_date,
            "source": "Tokopedia",
            "query": "ALL",
            "status": "blocked",
            "rows_returned": 0,
            "notes": f"tokopaedi import failed: {exc}",
        }]

    for keyword in keywords:
        query_count = 0
        try:
            products = search(keyword=keyword, max_result=max_result)
        except Exception as exc:
            print(f"Search failed for {keyword}: {exc}")
            manifest.append({
                "scrape_date": scrape_date,
                "source": "Tokopedia",
                "query": keyword,
                "status": "error",
                "rows_returned": 0,
                "notes": f"{type(exc).__name__}: {exc}",
            })
            continue

        if not products:
            print(f"No products returned for {keyword}")
            manifest.append({
                "scrape_date": scrape_date,
                "source": "Tokopedia",
                "query": keyword,
                "status": "empty",
                "rows_returned": 0,
                "notes": "No products returned",
            })
            continue

        for p in products:
            shop = _safe_get(p, "shop", None)
            rows.append({
                "scrape_date": scrape_date,
                "platform": "Tokopedia",
                "source_query": keyword,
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
            query_count += 1
        manifest.append({
            "scrape_date": scrape_date,
            "source": "Tokopedia",
            "query": keyword,
            "status": "ok",
            "rows_returned": query_count,
            "notes": f"max_result={max_result}",
        })

    df = pd.DataFrame(rows, columns=RAW_COLUMNS)
    before = len(df)
    df = dedupe_rows(df)
    manifest.append({
        "scrape_date": scrape_date,
        "source": "Tokopedia",
        "query": "DEDUPLICATION",
        "status": "ok",
        "rows_returned": len(df),
        "notes": f"raw_before_dedupe={before}; duplicates_removed={before-len(df)}",
    })
    return df, manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-result", type=int, default=60)
    parser.add_argument("--keywords", nargs="*", default=None, help="Optional override keyword list")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    df, manifest = extract_tokopedia(max_result=args.max_result, keywords=args.keywords)
    out = RAW_DIR / f"ecommerce_tokopedia_{stamp}.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    manifest_out = STATUS_DIR / f"tokopedia_query_manifest_{stamp}.csv"
    pd.DataFrame(manifest).to_csv(manifest_out, index=False, encoding="utf-8")
    print(f"Saved raw ecommerce data: {out} rows={len(df)}")
    print(f"Saved Tokopedia query manifest: {manifest_out} rows={len(manifest)}")


if __name__ == "__main__":
    main()
