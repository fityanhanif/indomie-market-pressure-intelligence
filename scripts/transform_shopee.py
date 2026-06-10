"""Clean logged-in Shopee search listings into staging + mart files."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "shopee"
STAGING_DIR = ROOT / "data" / "staging"
MART_DIR = ROOT / "data" / "marts"

EXCLUDE_TARGET_TERMS = [
    "kuah", "all varian", "bebas pilih", "rendang", "aceh", "soto", "kari",
    "ayam bawang", "kaldu ayam", "jumbo", "kriuk", "geprek", "hype abis",
]


def clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).lower()
    text = re.sub(r"[–—]", "-", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_brand(name: str) -> str:
    return "Indomie" if "indomie" in name else "Unknown"


def parse_variant(name: str) -> str:
    if "goreng" in name:
        return "Goreng"
    if "kari" in name:
        return "Kari Ayam"
    if "soto" in name:
        return "Soto"
    if "ayam bawang" in name:
        return "Ayam Bawang"
    return "Mixed/Unknown"


def parse_pack_quantity(name: str) -> int:
    # Explicit single-unit wording wins over carton words in noisy titles.
    if re.search(r"\b(ecer|eceran|satuan|per\s*(bungkus|pcs?|buah)|1\s*(buah|pcs?|pc|bungkus))\b", name):
        return 1

    patterns = [
        r"isi\s*(\d+)",
        r"(\d+)\s*(?:x|\*)\s*(?:\d+\s*)?(?:gr|g|gram)?",
        r"(\d+)\s*(?:pcs|pc|bungkus|buah|pack|pcs\.|pck)",
        r"(\d+)\s*'?s\b",
        r"paket\s*(\d+)",
    ]
    for pat in patterns:
        m = re.search(pat, name)
        if m:
            qty = int(m.group(1))
            if 1 <= qty <= 120:
                return qty

    # Common Indomie carton sizes. Goreng standard is usually 40 pcs; jumbo is often 24.
    if any(term in name for term in ["dus", "dos", "kardus", "karton", "carton", "ctn"]):
        if "jumbo" in name:
            return 24
        return 40
    return 1


def confidence_reason(row: pd.Series) -> str:
    name = row["clean_product_name"]
    if row["brand"] != "Indomie":
        return "not_indomie"
    if "goreng" not in name:
        return "not_goreng"
    if any(term in name for term in EXCLUDE_TARGET_TERMS):
        return "mixed_or_non_standard_variant"
    if row["price_per_pack"] < 1500 or row["price_per_pack"] > 8000:
        return "price_per_pack_outlier"
    return "usable_goreng_price"


def load_latest_raw() -> pd.DataFrame:
    files = sorted(RAW_DIR.glob("shopee_loggedin_search_*.csv"))
    if not files:
        raise FileNotFoundError(f"No Shopee logged-in raw files found in {RAW_DIR}")
    return pd.read_csv(files[-1])


def transform(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["clean_product_name"] = out["product_name"].apply(clean_text)
    out["brand"] = out["clean_product_name"].apply(parse_brand)
    out["variant"] = out["clean_product_name"].apply(parse_variant)
    out["pack_quantity"] = out["clean_product_name"].apply(parse_pack_quantity)
    out["price"] = pd.to_numeric(out["price"], errors="coerce")
    out["sold_count"] = pd.to_numeric(out["sold_count"], errors="coerce").fillna(0).astype(int)
    out["rating"] = pd.to_numeric(out["rating"], errors="coerce")
    out["review_count"] = pd.to_numeric(out["review_count"], errors="coerce").fillna(0).astype(int)
    out["price_per_pack"] = out["price"] / out["pack_quantity"].replace(0, 1)
    out["cleaning_status"] = out.apply(confidence_reason, axis=1)
    out["is_usable_price_index"] = out["cleaning_status"].eq("usable_goreng_price")
    return out


def build_mart(cleaned: pd.DataFrame) -> pd.DataFrame:
    usable = cleaned[cleaned["is_usable_price_index"]].copy()
    if usable.empty:
        return pd.DataFrame([{
            "date": cleaned["scrape_date"].max() if "scrape_date" in cleaned else None,
            "platform": "Shopee",
            "usable_product_count": 0,
            "raw_product_count": len(cleaned),
        }])
    return pd.DataFrame([{
        "date": usable["scrape_date"].max(),
        "platform": "Shopee",
        "raw_product_count": len(cleaned),
        "usable_product_count": len(usable),
        "median_price_per_pack": usable["price_per_pack"].median(),
        "min_price_per_pack": usable["price_per_pack"].min(),
        "max_price_per_pack": usable["price_per_pack"].max(),
        "p25_price_per_pack": usable["price_per_pack"].quantile(0.25),
        "p75_price_per_pack": usable["price_per_pack"].quantile(0.75),
        "median_sold_count": usable["sold_count"].median(),
        "total_sold_count": usable["sold_count"].sum(),
        "unique_locations": usable["seller_location"].nunique(),
        "avg_rating": usable["rating"].mean(),
    }])


def main() -> None:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    MART_DIR.mkdir(parents=True, exist_ok=True)
    raw = load_latest_raw()
    cleaned = transform(raw)

    csv_path = STAGING_DIR / "shopee_products_cleaned.csv"
    parquet_path = STAGING_DIR / "shopee_products_cleaned.parquet"
    cleaned.to_csv(csv_path, index=False, encoding="utf-8")
    cleaned.to_parquet(parquet_path, index=False)

    mart = build_mart(cleaned)
    mart_path = MART_DIR / "mart_shopee_price_index.csv"
    mart.to_csv(mart_path, index=False, encoding="utf-8")

    status_counts = cleaned["cleaning_status"].value_counts().to_dict()
    print(f"Saved cleaned Shopee data: {csv_path} rows={len(cleaned)}")
    print(f"Saved Shopee mart: {mart_path}")
    print(f"status_counts={status_counts}")
    if not mart.empty:
        print(mart.to_string(index=False))


if __name__ == "__main__":
    main()
