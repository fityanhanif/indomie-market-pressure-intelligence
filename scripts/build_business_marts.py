"""Build blueprint v2 business marts and dashboard JSON assets.

Implements the revised project positioning:
Indomie Market Pressure & Business Strategy Intelligence.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARTS = DATA / "marts"
STAGING = DATA / "staging"
RAW = DATA / "raw"
ASSETS = ROOT / "dashboard" / "assets"
DOCS = ROOT / "docs"

COMPETITOR_BRANDS = ["Mie Sedaap", "Sarimi", "Supermi", "Gaga", "Lemonilo"]


def clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value).lower()).strip()


def parse_brand(name: str, fallback: str = "Unknown") -> str:
    n = clean_text(name)
    if "indomie" in n:
        return "Indomie"
    if "sedaap" in n or "sedap" in n:
        return "Mie Sedaap"
    if "sarimi" in n:
        return "Sarimi"
    if "supermi" in n:
        return "Supermi"
    if "lemonilo" in n:
        return "Lemonilo"
    if re.search(r"\bgaga\b|gaga 100|mie gaga", n):
        return "Gaga"
    return fallback


def parse_variant(name: str) -> str:
    n = clean_text(name)
    if "goreng" in n:
        return "Goreng"
    if "kari" in n:
        return "Kari Ayam"
    if "soto" in n:
        return "Soto"
    return "Mixed/Unknown"


def parse_pack_quantity(name: str) -> int:
    n = clean_text(name)
    if re.search(r"\b(ecer|eceran|satuan|per\s*(bungkus|pcs?|buah)|1\s*(buah|pcs?|pc|bungkus))\b", n):
        return 1
    patterns = [
        r"isi\s*(\d+)",
        r"(\d+)\s*(?:x|\*)\s*(?:\d+\s*)?(?:gr|g|gram)?",
        r"(\d+)\s*(?:pcs|pc|bungkus|buah|pack|renceng|pcs\.|pck)",
        r"paket\s*(\d+)",
    ]
    for pat in patterns:
        m = re.search(pat, n)
        if m:
            qty = int(m.group(1))
            if 1 <= qty <= 120:
                return qty
    if any(term in n for term in ["dus", "dos", "kardus", "karton", "carton", "ctn"]):
        return 40
    return 1


def to_num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def clamp(x: float, lo: float = 0, hi: float = 100) -> float:
    if pd.isna(x) or math.isnan(float(x)):
        return 0.0
    return max(lo, min(hi, float(x)))


def safe_json(obj):
    if isinstance(obj, dict):
        return {k: safe_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [safe_json(v) for v in obj]
    if isinstance(obj, (pd.Timestamp,)):
        return obj.isoformat()
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    if pd.isna(obj) if not isinstance(obj, (list, dict, tuple)) else False:
        return None
    return obj


def load_indomie_marketplace() -> pd.DataFrame:
    frames = []
    tok = STAGING / "ecommerce_products_cleaned.csv"
    if tok.exists():
        df = pd.read_csv(tok)
        df["seller_city"] = df.get("seller_city", "")
        df["cleaning_status"] = df["is_target_product"].map(lambda x: "usable_goreng_price" if bool(x) else "not_target")
        df["is_usable_price_index"] = df["is_target_product"].astype(bool) & df["price_per_pack"].between(1500, 8000)
        frames.append(df[["scrape_date", "platform", "product_name", "brand", "variant", "pack_quantity", "seller_name", "seller_city", "price", "price_per_pack", "sold_count", "rating", "review_count", "product_url", "is_usable_price_index", "cleaning_status"]])
    shp = STAGING / "shopee_products_cleaned.csv"
    if shp.exists():
        df = pd.read_csv(shp)
        df = df.rename(columns={"seller_location": "seller_city"})
        df["seller_name"] = ""
        frames.append(df[["scrape_date", "platform", "product_name", "brand", "variant", "pack_quantity", "seller_name", "seller_city", "price", "price_per_pack", "sold_count", "rating", "review_count", "product_url", "is_usable_price_index", "cleaning_status"]])
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    for c in ["price", "price_per_pack", "sold_count", "rating", "review_count"]:
        out[c] = to_num(out[c])
    out["brand"] = "Indomie"
    return out


def build_competitors() -> pd.DataFrame:
    files = sorted((RAW / "competitors").glob("competitor_tokopedia_*.csv"))
    if not files:
        return pd.DataFrame()
    raw = pd.read_csv(files[-1])
    out = raw.copy()
    out["clean_product_name"] = out["product_name"].apply(clean_text)
    out["brand"] = out.apply(lambda r: parse_brand(r["product_name"], r.get("brand_query", "Unknown")), axis=1)
    out["variant"] = out["clean_product_name"].apply(parse_variant)
    out["pack_quantity"] = out["clean_product_name"].apply(parse_pack_quantity)
    out["price"] = to_num(out["price"])
    out["sold_count"] = to_num(out["sold_count"]).fillna(0)
    out["rating"] = to_num(out["rating"])
    out["review_count"] = to_num(out["review_count"]).fillna(0)
    out["price_per_pack"] = out["price"] / out["pack_quantity"].replace(0, 1)
    out["is_usable_competitor_index"] = (
        out["brand"].isin(COMPETITOR_BRANDS)
        & out["clean_product_name"].str.contains("goreng", na=False)
        & out["price_per_pack"].between(1000, 15000)
    )
    out["cleaning_reason"] = "usable_competitor_goreng"
    out.loc[~out["brand"].isin(COMPETITOR_BRANDS), "cleaning_reason"] = "brand_not_matched"
    out.loc[~out["clean_product_name"].str.contains("goreng", na=False), "cleaning_reason"] = "not_goreng"
    out.loc[~out["price_per_pack"].between(1000, 15000), "cleaning_reason"] = "price_per_pack_outlier"
    out_path = STAGING / "competitor_products_cleaned.csv"
    out.to_csv(out_path, index=False, encoding="utf-8")
    try:
        out.to_parquet(STAGING / "competitor_products_cleaned.parquet", index=False)
    except Exception:
        pass
    return out


def marketplace_benchmark(indomie: pd.DataFrame) -> pd.DataFrame:
    usable = indomie[indomie["is_usable_price_index"]].copy()
    if usable.empty:
        return pd.DataFrame()
    g = usable.groupby("platform").agg(
        median_price_per_pack=("price_per_pack", "median"),
        min_price_per_pack=("price_per_pack", "min"),
        max_price_per_pack=("price_per_pack", "max"),
        p25_price_per_pack=("price_per_pack", lambda s: s.quantile(.25)),
        p75_price_per_pack=("price_per_pack", lambda s: s.quantile(.75)),
        usable_product_count=("product_name", "count"),
        median_sold_count=("sold_count", "median"),
        total_sold_count=("sold_count", "sum"),
        avg_rating=("rating", "mean"),
        unique_seller_cities=("seller_city", "nunique"),
    ).reset_index()
    g.insert(0, "date", usable["scrape_date"].max())
    g.to_csv(MARTS / "mart_marketplace_price_benchmark.csv", index=False, encoding="utf-8")
    return g


def competitor_positioning(indomie: pd.DataFrame, competitors: pd.DataFrame) -> pd.DataFrame:
    frames = []
    usable_indomie = indomie[indomie["is_usable_price_index"]].copy()
    usable_indomie["is_usable"] = True
    frames.append(usable_indomie[["scrape_date", "platform", "brand", "product_name", "price_per_pack", "sold_count", "rating", "review_count"]])
    if not competitors.empty:
        comp = competitors[competitors["is_usable_competitor_index"]].copy()
        frames.append(comp[["scrape_date", "platform", "brand", "product_name", "price_per_pack", "sold_count", "rating", "review_count"]])
    all_df = pd.concat(frames, ignore_index=True)
    summary = all_df.groupby("brand").agg(
        product_count=("product_name", "count"),
        median_price_per_pack=("price_per_pack", "median"),
        total_sold_count=("sold_count", "sum"),
        median_sold_count=("sold_count", "median"),
        avg_rating=("rating", "mean"),
        total_review_count=("review_count", "sum"),
    ).reset_index()
    indomie_price = float(summary.loc[summary["brand"].eq("Indomie"), "median_price_per_pack"].iloc[0])
    indomie_sold = float(summary.loc[summary["brand"].eq("Indomie"), "total_sold_count"].iloc[0])
    summary["price_gap_vs_indomie"] = summary["median_price_per_pack"] - indomie_price
    summary["price_gap_pct_vs_indomie"] = summary["price_gap_vs_indomie"] / indomie_price
    summary["sold_share_proxy"] = summary["total_sold_count"] / summary["total_sold_count"].sum()
    med_price = summary["median_price_per_pack"].median()
    med_sold = summary["total_sold_count"].median()
    def quad(r):
        high_price = r["median_price_per_pack"] >= med_price
        high_demand = r["total_sold_count"] >= med_sold
        if high_price and high_demand:
            return "Pricing Power"
        if (not high_price) and high_demand:
            return "Value Challenger"
        if high_price and not high_demand:
            return "Overpriced Risk"
        return "Weak Position"
    summary["pricing_power_quadrant"] = summary.apply(quad, axis=1)
    summary.to_csv(MARTS / "mart_competitor_positioning.csv", index=False, encoding="utf-8")
    return summary


def combine_social() -> pd.DataFrame:
    paths = [
        RAW / "social" / "youtube_mentions_20260610.csv",
        RAW / "social" / "social_platform_discovery_20260610.csv",
        RAW / "social" / "social_loggedin_browser_20260610.csv",
    ]
    rows = []
    for path in paths:
        if not path.exists():
            continue
        df = pd.read_csv(path)
        for _, r in df.iterrows():
            text = str(r.get("text", "") or r.get("title", ""))
            rows.append({
                "collection_date": r.get("scrape_date", ""),
                "platform": r.get("platform", ""),
                "keyword": r.get("source_query", ""),
                "text_raw": text,
                "text_clean": clean_text(text),
                "source_url": r.get("url", r.get("source_url", "")),
                "sentiment_label": r.get("sentiment_label", "neutral_or_unclear"),
                "engagement_proxy": r.get("view_count", ""),
            })
    social = pd.DataFrame(rows)
    if social.empty:
        return social
    social["topic_label"] = social["text_clean"].apply(classify_topic)
    social["topic_group"] = social["topic_label"].map(topic_group)
    # Preserve the original price-pain metric as the headline KPI so it stays
    # comparable with the earlier 304/690 baseline. Topic labels are a separate
    # business-insight layer, not a replacement for the original sentiment flag.
    social["price_pain_flag"] = social["sentiment_label"].eq("price_pain")
    social["sentiment_score"] = social["sentiment_label"].map({"price_pain": -1, "positive_or_value": 1}).fillna(0)
    social.insert(0, "record_id", range(1, len(social) + 1))
    social.to_csv(STAGING / "social_records_topics.csv", index=False, encoding="utf-8")
    topic_mart = social.groupby(["topic_group", "topic_label"]).agg(records=("record_id", "count")).reset_index()
    topic_mart["share"] = topic_mart["records"] / len(social)
    topic_mart.to_csv(MARTS / "mart_social_topics.csv", index=False, encoding="utf-8")
    pain = pd.DataFrame([{
        "collection_date": social["collection_date"].max(),
        "total_social_records": len(social),
        "price_pain_records": int(social["price_pain_flag"].sum()),
        "price_pain_rate": float(social["price_pain_flag"].mean()),
        "promo_hunting_share": float((social["topic_label"] == "promo_hunting").mean()),
        "competitor_comparison_share": float((social["topic_label"] == "competitor_comparison").mean()),
        "brand_switching_signal_share": float((social["topic_label"] == "brand_switching_signal").mean()),
        "positive_loyalty_share": float(social["topic_group"].eq("Brand Loyalty").mean()),
    }])
    pain.to_csv(MARTS / "mart_social_price_pain.csv", index=False, encoding="utf-8")
    return social


def classify_topic(text: str) -> str:
    t = clean_text(text)
    if re.search(r"pindah|switch|ganti (ke|sama)|mending .*sedaap|mending .*sarimi|mending .*gaga|mending .*lemonilo", t):
        return "brand_switching_signal"
    if re.search(r"sedaap|sarimi|supermi|gaga|lemonilo|kompetitor|banding", t):
        return "competitor_comparison"
    if re.search(r"promo|diskon|voucher|gratis ongkir|murah|hemat|worth|value", t):
        return "promo_hunting"
    if re.search(r"kecil|mengecil|menyusut|shrink|porsi", t):
        return "shrinkflation_porsi_kecil"
    if re.search(r"dulu|jaman|zaman|nostalgia|seribu|2 ribu|2000|2500", t):
        return "nostalgia_harga_murah"
    if re.search(r"harga naik|naik harga", t):
        return "harga_naik"
    if re.search(r"mahal|kemahalan|goceng|5k|5000", t):
        return "mahal"
    if re.search(r"enak|lezat|favorit|selera|rasa|nagih", t):
        return "taste_loyalty"
    if re.search(r"cinta|love|legend|nomor satu|juara", t):
        return "brand_love"
    if re.search(r"stok|habis|langka|tersedia", t):
        return "availability_stock"
    if re.search(r"harga|price|inflasi", t):
        return "price_complaint"
    return "neutral_mention"


def topic_group(topic: str) -> str:
    if topic in {"price_complaint", "harga_naik", "mahal", "nostalgia_harga_murah", "shrinkflation_porsi_kecil"}:
        return "Price Pain"
    if topic in {"promo_hunting", "bundle_value"}:
        return "Promo/Value Seeking"
    if topic in {"competitor_comparison", "brand_switching_signal"}:
        return "Competitor Comparison"
    if topic in {"taste_loyalty", "brand_love"}:
        return "Brand Loyalty"
    if topic == "availability_stock":
        return "Availability"
    return "Neutral"


def macro_pressure() -> pd.DataFrame:
    p = MARTS / "mart_historical_macro_timeseries_5y.csv"
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p)
    latest_month = df["month"].max()
    latest = df[df["month"] == latest_month].copy()
    labels = {
        "USD/IDR exchange rate": 0.30,
        "Wheat futures": 0.25,
        "WTI crude oil futures": 0.20,
    }
    weighted = 0
    wsum = 0
    rows = []
    for name, weight in labels.items():
        r = latest[latest["series_name"].eq(name)]
        if r.empty:
            continue
        idx = float(r["index_100_start"].iloc[0])
        score = clamp((idx - 90) / 70 * 100)
        rows.append({"month": latest_month, "indicator": name, "index_100_start": idx, "pressure_score": score, "weight": weight})
        weighted += score * weight
        wsum += weight
    bps = RAW / "bps" / "bps_inflation_release_20260610.csv"
    food_score = 0.0
    if bps.exists():
        bdf = pd.read_csv(bps)
        # Use highest current inflation line as a conservative proxy if food-specific line is unavailable.
        vals = pd.to_numeric(bdf.get("value"), errors="coerce").dropna()
        if len(vals):
            food_score = clamp(vals.max() / 8 * 100)
    rows.append({"month": latest_month, "indicator": "BPS inflation current proxy", "index_100_start": None, "pressure_score": food_score, "weight": 0.15})
    # BI Rate history not yet available; current context score is intentionally neutral.
    rows.append({"month": latest_month, "indicator": "BI Rate context", "index_100_start": None, "pressure_score": 50.0, "weight": 0.10})
    weighted += food_score * 0.15 + 50.0 * 0.10
    wsum += 0.25
    out = pd.DataFrame(rows)
    out.to_csv(MARTS / "mart_macro_pressure_components.csv", index=False, encoding="utf-8")
    score = pd.DataFrame([{
        "month": latest_month,
        "macro_pressure_score": weighted / wsum if wsum else 0,
        "method_note": "Weighted proxy from USD/IDR, wheat, oil, current BPS inflation proxy, and neutral BI Rate context. Not direct Indomie price causality.",
    }])
    score.to_csv(MARTS / "mart_macro_pressure_score.csv", index=False, encoding="utf-8")
    return score


def icbp_margin_risk(macro_score: float) -> pd.DataFrame:
    p = STAGING / "icbp_financials_cleaned.csv"
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p).sort_values("period")
    if df.empty:
        return pd.DataFrame()
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest
    cogs_ratio_pressure = clamp((float(latest["cogs_ratio"]) - 0.55) / 0.25 * 100)
    gross_margin_decline = clamp((float(prev["gross_margin"]) - float(latest["gross_margin"])) / 0.08 * 100)
    op_margin_decline = clamp((float(prev["operating_margin"]) - float(latest["operating_margin"])) / 0.06 * 100)
    score = 0.35*cogs_ratio_pressure + 0.30*gross_margin_decline + 0.20*op_margin_decline + 0.15*macro_score
    out = pd.DataFrame([{
        "period": latest["period"],
        "revenue": latest["revenue"],
        "cogs_ratio": latest["cogs_ratio"],
        "gross_margin": latest["gross_margin"],
        "operating_margin": latest["operating_margin"],
        "net_margin": latest["net_margin"],
        "gross_margin_change_yoy": float(latest["gross_margin"]) - float(prev["gross_margin"]),
        "margin_risk_score": score,
        "risk_level": label_level(score),
        "method_note": "Financial statement data from Yahoo Finance feed; not parsed directly from audited ICBP annual report.",
    }])
    out.to_csv(MARTS / "mart_icbp_margin_risk.csv", index=False, encoding="utf-8")
    return out


def label_level(score: float) -> str:
    if score < 34:
        return "Low"
    if score < 67:
        return "Medium"
    return "High"


def final_scores(benchmark, competitor, social, macro, margin):
    pain = pd.read_csv(MARTS / "mart_social_price_pain.csv") if (MARTS / "mart_social_price_pain.csv").exists() else pd.DataFrame()
    if pain.empty:
        consumer_pain_score = 0
        positive_loyalty = 0
    else:
        pr = float(pain["price_pain_rate"].iloc[0]) * 100
        promo = float(pain["promo_hunting_share"].iloc[0]) * 100
        comp = float(pain["competitor_comparison_share"].iloc[0]) * 100
        switch = float(pain["brand_switching_signal_share"].iloc[0]) * 100
        positive_loyalty = float(pain["positive_loyalty_share"].iloc[0]) * 100
        consumer_pain_score = clamp(0.50*pr + 0.20*promo + 0.20*comp + 0.10*switch)

    ind = competitor[competitor["brand"].eq("Indomie")].iloc[0]
    max_sold = competitor["total_sold_count"].max() or 1
    max_reviews = competitor["total_review_count"].max() or 1
    demand_score = clamp(float(ind["total_sold_count"]) / max_sold * 100)
    rating_score = clamp((float(ind["avg_rating"]) - 4.0) / 1.0 * 100)
    review_score = clamp(float(ind["total_review_count"]) / max_reviews * 100)
    premium_tolerance = 65.0 if ind["pricing_power_quadrant"] == "Pricing Power" else 45.0
    official_sku_presence = 100.0
    pricing_power_score = 0.30*demand_score + 0.25*rating_score + 0.20*review_score + 0.15*premium_tolerance + 0.10*official_sku_presence
    brand_resilience_score = 0.35*demand_score + 0.25*rating_score + 0.20*review_score + 0.20*positive_loyalty

    macro_score = float(macro["macro_pressure_score"].iloc[0]) if not macro.empty else 0
    margin_risk = float(margin["margin_risk_score"].iloc[0]) if not margin.empty else 0
    competitors_only = competitor[~competitor["brand"].eq("Indomie")]
    lower_price_high_demand = competitors_only[(competitors_only["median_price_per_pack"] < float(ind["median_price_per_pack"])) & (competitors_only["total_sold_count"] > competitors_only["total_sold_count"].median())]
    competitor_pressure_score = clamp(len(lower_price_high_demand) / max(len(competitors_only), 1) * 100)
    inverse_brand_resilience_risk = 100 - brand_resilience_score
    final = 0.30*consumer_pain_score + 0.25*macro_score + 0.20*margin_risk + 0.15*competitor_pressure_score + 0.10*inverse_brand_resilience_risk
    verdict = "Stable" if final < 34 else "Moderate Pressure" if final < 67 else "High Pressure"
    action = "maintain current strategy" if final < 34 else "protect core SKU + monitor competitor gap" if final < 67 else "strategic action needed: bundle/promo/channel/margin protection"

    out = pd.DataFrame([{
        "date": benchmark["date"].max() if not benchmark.empty else "",
        "consumer_pain_score": consumer_pain_score,
        "pricing_power_score": pricing_power_score,
        "macro_pressure_score": macro_score,
        "margin_risk_score": margin_risk,
        "brand_resilience_score": brand_resilience_score,
        "competitor_pressure_score": competitor_pressure_score,
        "final_market_pressure_score": final,
        "final_verdict": verdict,
        "business_action_label": action,
    }])
    out.to_csv(MARTS / "mart_final_market_pressure_score.csv", index=False, encoding="utf-8")
    return out


def build_dashboard_asset(benchmark, competitor, social, macro, margin, final):
    pain = pd.read_csv(MARTS / "mart_social_price_pain.csv")
    topics = pd.read_csv(MARTS / "mart_social_topics.csv")
    shopee_row = benchmark[benchmark["platform"].eq("Shopee")]
    toko_row = benchmark[benchmark["platform"].eq("Tokopedia")]
    sho = float(shopee_row["median_price_per_pack"].iloc[0]) if not shopee_row.empty else None
    tok = float(toko_row["median_price_per_pack"].iloc[0]) if not toko_row.empty else None
    gap = tok - sho if tok is not None and sho is not None else None
    ind = competitor[competitor["brand"].eq("Indomie")].iloc[0]
    comp_only = competitor[~competitor["brand"].eq("Indomie")].copy()
    cheapest = comp_only.sort_values("median_price_per_pack").iloc[0].to_dict() if not comp_only.empty else {}
    asset = {
        "project_name": "Indomie Market Pressure & Business Strategy Intelligence",
        "generated_from": "real marketplace/social/macro/financial public data only; no fabricated historical Indomie prices",
        "kpis": {
            "tokopedia_median_price_per_pack": tok,
            "shopee_median_price_per_pack": sho,
            "platform_gap_rupiah": gap,
            "social_price_pain_rate": float(pain["price_pain_rate"].iloc[0]),
            "competitor_price_gap_cheapest_vs_indomie": float(cheapest.get("price_gap_vs_indomie", 0)) if cheapest else None,
            "pricing_power_score": float(final["pricing_power_score"].iloc[0]),
            "macro_pressure_score": float(final["macro_pressure_score"].iloc[0]),
            "margin_risk_score": float(final["margin_risk_score"].iloc[0]),
            "final_market_pressure_score": float(final["final_market_pressure_score"].iloc[0]),
            "final_verdict": final["final_verdict"].iloc[0],
            "business_action_label": final["business_action_label"].iloc[0],
        },
        "marketplace_benchmark": benchmark.to_dict(orient="records"),
        "competitor_positioning": competitor.to_dict(orient="records"),
        "social_price_pain": pain.to_dict(orient="records"),
        "social_topics": topics.sort_values("records", ascending=False).to_dict(orient="records"),
        "macro_pressure": macro.to_dict(orient="records"),
        "icbp_margin_risk": margin.to_dict(orient="records"),
        "final_score": final.to_dict(orient="records"),
        "recommendations": [
            {"title": "Protect core SKU price anchor", "detail": "Jaga Indomie Goreng Original sebagai anchor affordability; hindari kenaikan broad saat social pain tinggi."},
            {"title": "Use bundle/multipack for value perception", "detail": "Dorong bundle yang menurunkan price per pack tanpa merusak positioning harga satuan."},
            {"title": "Monitor competitor price gap", "detail": "Pantau Mie Sedaap/Sarimi/Supermi/Gaga/Lemonilo sebagai batas pricing power dan switching risk."},
            {"title": "Platform-specific promo", "detail": "Gunakan promo lebih taktis pada platform/seller city dengan median price lebih tinggi."},
            {"title": "Margin protection", "detail": "Gunakan procurement dan supply-chain efficiency sebelum broad price increase ketika margin risk naik."},
        ],
        "limitations": [
            "Marketplace data adalah snapshot publik per 10 Juni 2026, bukan transaksi resmi.",
            "Harga Indomie historis 5 tahun langsung belum tersedia dan tidak dibackfill palsu.",
            "Social snippets bukan representasi populasi nasional.",
            "BPS/current macro proxy bukan bukti kausal langsung terhadap harga Indomie.",
            "ICBP financial feed dari Yahoo Finance perlu divalidasi lagi dengan annual report audited untuk final investor-grade analysis.",
        ],
    }
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "market_pressure_intelligence.json").write_text(json.dumps(safe_json(asset), ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def main() -> None:
    MARTS.mkdir(parents=True, exist_ok=True)
    STAGING.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    indomie = load_indomie_marketplace()
    competitors = build_competitors()
    benchmark = marketplace_benchmark(indomie)
    comp = competitor_positioning(indomie, competitors)
    social = combine_social()
    macro = macro_pressure()
    margin = icbp_margin_risk(float(macro["macro_pressure_score"].iloc[0]) if not macro.empty else 0)
    final = final_scores(benchmark, comp, social, macro, margin)
    build_dashboard_asset(benchmark, comp, social, macro, margin, final)
    print("Built blueprint v2 business marts:")
    for f in [
        "mart_marketplace_price_benchmark.csv", "mart_competitor_positioning.csv",
        "mart_social_topics.csv", "mart_social_price_pain.csv", "mart_macro_pressure_score.csv",
        "mart_icbp_margin_risk.csv", "mart_final_market_pressure_score.csv",
    ]:
        p = MARTS / f
        print(f"- {p} rows={len(pd.read_csv(p)) if p.exists() else 0}")
    print(f"- {ASSETS / 'market_pressure_intelligence.json'}")
    print(final.to_string(index=False))


if __name__ == "__main__":
    main()
