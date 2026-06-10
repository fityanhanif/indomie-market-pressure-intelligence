"""Transform raw marketplace listings into cleaned staging data."""
from __future__ import annotations

import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
STAGING_DIR = ROOT / "data" / "staging"

EXCLUDE_TERMS = [
    "rendang", "ayam bawang", "soto", "aceh", "jumbo", "bundle campur",
    "cakalang", "palembang", "cabe bubuk", "kuah",
]


def clean_text(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_brand(name: str) -> str:
    if "indomie" in name:
        return "Indomie"
    if "mie sedaap" in name or "sedaap" in name:
        return "Mie Sedaap"
    return "Unknown"


def parse_variant(name: str) -> str:
    if "goreng" in name and "original" in name:
        return "Goreng Original"
    if "goreng" in name:
        return "Goreng"
    return "Unknown"


def parse_pack_quantity(name: str) -> int:
    # If the listing explicitly sells per piece, do not treat the word
    # "kartonan" in the same title as a carton listing.
    if "per bungkus" in name or "per pcs" in name or "per pc" in name:
        return 1

    patterns = [
        r"isi\s*(\d+)",
        r"paket\s*(\d+)",
        r"pack\s*(\d+)",
        r"(\d+)\s*pcs",
        r"(\d+)\s*pc",
        r"(\d+)\s*bungkus",
        r"(\d+)\s*'?s",
    ]
    for pat in patterns:
        m = re.search(pat, name)
        if m:
            qty = int(m.group(1))
            return max(qty, 1)
    if any(term in name for term in ["dus", "dos", "kardus", "karton", "carton", "ctn"]):
        return 40
    return 1


def is_target_product(name: str) -> bool:
    if "indomie" not in name or "goreng" not in name:
        return False
    if any(term in name for term in EXCLUDE_TERMS):
        return False
    return True


def load_latest_raw() -> pd.DataFrame:
    files = sorted(RAW_DIR.glob("ecommerce_tokopedia_*.csv"))
    if not files:
        raise FileNotFoundError(f"No raw ecommerce files found in {RAW_DIR}")
    return pd.read_csv(files[-1])


def transform(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[
            "scrape_date", "platform", "product_name", "clean_product_name", "brand",
            "variant", "pack_quantity", "seller_name", "seller_city", "price",
            "original_price", "discount_rate", "price_per_pack", "sold_count", "rating",
            "review_count", "product_url", "is_target_product"
        ])

    out = df.copy()
    out["clean_product_name"] = out["product_name"].apply(clean_text)
    out["brand"] = out["clean_product_name"].apply(parse_brand)
    out["variant"] = out["clean_product_name"].apply(parse_variant)
    out["pack_quantity"] = out["clean_product_name"].apply(parse_pack_quantity)
    out["is_target_product"] = out["clean_product_name"].apply(is_target_product)
    out["price"] = pd.to_numeric(out.get("price"), errors="coerce")
    out["sold_count"] = pd.to_numeric(out.get("sold_count"), errors="coerce")
    out["price_per_pack"] = out["price"] / out["pack_quantity"].replace(0, 1)
    return out


def main() -> None:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    raw = load_latest_raw()
    stg = transform(raw)
    out = STAGING_DIR / "ecommerce_products_cleaned.parquet"
    stg.to_parquet(out, index=False)
    stg.to_csv(STAGING_DIR / "ecommerce_products_cleaned.csv", index=False, encoding="utf-8")
    print(f"Saved staging data: {out} rows={len(stg)} target_rows={int(stg.get('is_target_product', pd.Series(dtype=bool)).sum())}")


if __name__ == "__main__":
    main()
