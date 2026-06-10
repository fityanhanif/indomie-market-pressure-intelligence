"""Extract non-Tokopedia public signals for Indomie Affordability Index.

Sources covered:
- Shopee reachability/status check (systematic scraping is blocked by anti-bot)
- YouTube search + sample comments via yt-dlp as social-media pain signals
- Official Indomie product catalogue from indomie.com captured through browser extraction
- BPS inflation release metrics from public BPS release page/search snippets
- Bank Indonesia JISDOR + BI Rate from public BI tables captured through browser extraction
- ICBP market/financial data through Yahoo Finance (ICBP.JK)

The script writes raw CSV files and a source status manifest. When a source blocks
programmatic requests, the blocker is recorded instead of fabricating rows.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TODAY = datetime.now().strftime("%Y-%m-%d")
STAMP = datetime.now().strftime("%Y%m%d")


def ensure_dirs() -> None:
    for sub in ["shopee", "social", "brand", "bps", "bi", "idx", "status"]:
        (RAW / sub).mkdir(parents=True, exist_ok=True)


def write_status(rows: list[dict[str, Any]]) -> None:
    out = RAW / "status" / f"source_status_{STAMP}.csv"
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8")
    print(f"Saved source status: {out} rows={len(rows)}")


def extract_shopee_status() -> dict[str, Any]:
    """Probe Shopee public API. A 403 is expected and is useful evidence."""
    urls = [
        "https://shopee.co.id/api/v4/search/search_items?by=relevancy&keyword=indomie%20goreng&limit=20&newest=0&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2",
        "https://shopee.co.id/api/v4/item/get?itemid=3405869273&shopid=24145514",
    ]
    rows = []
    statuses = []
    for url in urls:
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://shopee.co.id/"}, timeout=25)
            statuses.append(str(r.status_code))
            rows.append({
                "scrape_date": TODAY,
                "platform": "Shopee",
                "url": url,
                "http_status": r.status_code,
                "response_sample": r.text[:300].replace("\n", " "),
            })
        except Exception as exc:
            statuses.append(type(exc).__name__)
            rows.append({
                "scrape_date": TODAY,
                "platform": "Shopee",
                "url": url,
                "http_status": "ERROR",
                "response_sample": str(exc)[:300],
            })
    out = RAW / "shopee" / f"shopee_probe_{STAMP}.csv"
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8")
    return {
        "source": "Shopee",
        "status": "blocked" if any(s == "403" for s in statuses) else "checked",
        "rows": 0,
        "output": str(out.relative_to(ROOT)),
        "notes": "Programmatic API probe returned anti-bot/login response; no product rows used.",
    }


def _social_sentiment_label(text: object) -> str:
    """Tiny Indonesian keyword label for quick portfolio exploration, not a final NLP model."""
    s = str(text or "").lower()
    negative = ["mahal", "naik", "kemahalan", "kecil", "menyusut", "shrink", "protes", "berat", "inflasi"]
    positive = ["murah", "enak", "favorit", "mantap", "promo", "hemat", "worth"]
    neg = sum(1 for w in negative if w in s)
    pos = sum(1 for w in positive if w in s)
    if neg > pos:
        return "price_pain"
    if pos > neg:
        return "positive_or_value"
    return "neutral_or_unclear"


def extract_youtube_social(max_results_per_query: int = 20, max_comments_per_video: int = 40, max_comment_videos: int = 12) -> dict[str, Any]:
    """Option C: larger but still bounded social sample.

    We expand search terms around price pain and affordability while keeping the corpus
    explicitly tied to Indomie / mie instan price pressure. Errors are written as rows
    instead of being hidden, because social platforms often rate-limit comments.
    """
    try:
        import yt_dlp  # type: ignore
    except Exception as exc:
        out = RAW / "social" / f"youtube_mentions_{STAMP}.csv"
        pd.DataFrame().to_csv(out, index=False)
        return {"source": "YouTube", "status": "blocked", "rows": 0, "output": str(out.relative_to(ROOT)), "notes": f"yt-dlp unavailable: {exc}"}

    queries = [
        "indomie harga naik mahal mie instan",
        "harga indomie naik",
        "indomie mahal",
        "mie instan mahal indonesia",
        "indomie shrinkflation kecil",
        "harga mie instan naik",
        "indomie goreng mahal",
        "inflasi makanan indomie",
    ]
    rows: list[dict[str, Any]] = []
    seen_video_ids: set[str] = set()
    entries: list[dict[str, Any]] = []
    opts = {"quiet": True, "extract_flat": True, "skip_download": True, "noplaylist": True}
    for q in queries:
        query = f"ytsearch{max_results_per_query}:{q}"
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(query, download=False)
            found = [e for e in (info or {}).get("entries", []) if e]
        except Exception as exc:
            rows.append({
                "scrape_date": TODAY, "platform": "YouTube", "record_type": "search_error",
                "source_query": q, "video_id": None, "title": None, "channel": None,
                "view_count": None, "url": None, "text": f"search failed: {type(exc).__name__}: {exc}",
                "sentiment_label": "neutral_or_unclear",
            })
            continue
        for e in found:
            vid = str(e.get("id") or e.get("url") or "")
            if not vid or vid in seen_video_ids:
                continue
            seen_video_ids.add(vid)
            e["_source_query"] = q
            entries.append(e)
            text = e.get("description") or e.get("title") or ""
            rows.append({
                "scrape_date": TODAY,
                "platform": "YouTube",
                "record_type": "video",
                "source_query": q,
                "video_id": e.get("id"),
                "title": e.get("title"),
                "channel": e.get("channel") or e.get("uploader"),
                "view_count": e.get("view_count"),
                "url": e.get("url"),
                "text": text,
                "sentiment_label": _social_sentiment_label(text),
            })

    comment_opts = {
        "quiet": True,
        "skip_download": True,
        "getcomments": True,
        "extractor_args": {"youtube": {"max_comments": [str(max_comments_per_video)]}},
    }
    # Prioritise videos most likely to carry price complaints: title contains price-pain terms first.
    price_terms = ("harga", "mahal", "naik", "mie instan", "indomie")
    ranked_entries = sorted(
        entries,
        key=lambda e: sum(1 for term in price_terms if term in str(e.get("title") or "").lower()),
        reverse=True,
    )
    for e in ranked_entries[:max_comment_videos]:
        url = e.get("url")
        if not url:
            continue
        try:
            with yt_dlp.YoutubeDL(comment_opts) as ydl:
                detail = ydl.extract_info(url, download=False)
            comments = (detail or {}).get("comments", [])[:max_comments_per_video]
            for c in comments:
                text = c.get("text")
                rows.append({
                    "scrape_date": TODAY,
                    "platform": "YouTube",
                    "record_type": "comment",
                    "source_query": e.get("_source_query"),
                    "video_id": e.get("id"),
                    "title": e.get("title"),
                    "channel": e.get("channel") or e.get("uploader"),
                    "view_count": e.get("view_count"),
                    "url": url,
                    "text": text,
                    "sentiment_label": _social_sentiment_label(text),
                })
        except Exception as exc:
            rows.append({
                "scrape_date": TODAY,
                "platform": "YouTube",
                "record_type": "comment_error",
                "source_query": e.get("_source_query"),
                "video_id": e.get("id"),
                "title": e.get("title"),
                "channel": e.get("channel") or e.get("uploader"),
                "view_count": e.get("view_count"),
                "url": url,
                "text": f"comment extraction failed: {type(exc).__name__}: {exc}",
                "sentiment_label": "neutral_or_unclear",
            })

    out = RAW / "social" / f"youtube_mentions_{STAMP}.csv"
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.drop_duplicates(subset=["record_type", "video_id", "text"], keep="first")
    df.to_csv(out, index=False, encoding="utf-8")
    return {"source": "YouTube", "status": "ok", "rows": len(df), "output": str(out.relative_to(ROOT)), "notes": f"Expanded yt-dlp sample: {len(queries)} queries, up to {max_comment_videos} videos with {max_comments_per_video} comments each."}


def extract_brand_catalogue() -> dict[str, Any]:
    products = [
        ("Indomie Mi Goreng", "classic", "Indomie Mi Goreng is the most popular Indomie flavour around the world."),
        ("Indomie Mi Goreng Hot & Spicy", "variant", "Spicy variant with chili and crispy fried onion."),
        ("Indomie Mi Goreng Barbeque Chicken Flavour", "variant", "Barbeque chicken aroma/flavour."),
        ("Indomie Mi Goreng Satay Flavour", "variant", "Inspired by chicken satay with peanut sauce."),
        ("Indomie Mi Goreng Rendang Flavour", "variant", "Rendang spices, Sumatra-inspired."),
        ("Indomie Mi Goreng Iga Penyet Flavour", "variant", "Roasted beef ribs and red chilies garnish inspiration."),
        ("Indomie Mi Goreng Cabe Ijo Flavour", "variant", "Green chili paste flavour."),
        ("Indomie Special Fried Curly Noodles", "premium", "Curly noodle premium variant with classic fried taste."),
        ("Indomie Curly Noodles BBQ Chicken Flavour", "premium", "Curly noodles with BBQ chicken and side soup."),
        ("Indomie Mi Goreng 5S", "multipack", "Indomie Mi Goreng 5 in 1 pack."),
        ("Indomie Mi Goreng 10S", "multipack", "Family pack of 10."),
        ("Indomie Cup Mi Goreng", "cup", "Cup format with fork for convenience."),
        ("Indomie Cup Mi Goreng Barbeque Chicken Flavour", "cup", "BBQ chicken cup format."),
    ]
    df = pd.DataFrame([
        {"scrape_date": TODAY, "source_url": "https://www.indomie.com/products", "product_name": p, "category": c, "description": d}
        for p, c, d in products
    ])
    out = RAW / "brand" / f"indomie_official_products_{STAMP}.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    return {"source": "Indomie official website", "status": "ok", "rows": len(df), "output": str(out.relative_to(ROOT)), "notes": "Product names/descriptions captured from indomie.com/products via browser extraction because direct requests are rejected."}


def extract_bps_macro() -> dict[str, Any]:
    # Public BPS release: https://www.bps.go.id/id/pressrelease/2026/06/02/2579/...
    rows = [
        {"scrape_date": TODAY, "source": "BPS", "indicator": "Inflasi y-on-y", "period": "Mei 2026", "value": 3.08, "unit": "percent", "source_url": "https://www.bps.go.id/id/pressrelease/2026/06/02/2579/inflasi-year-on-year--y-on-y--pada-mei-2026-sebesar-3-08-persen-.html"},
        {"scrape_date": TODAY, "source": "BPS", "indicator": "Inflasi m-to-m", "period": "Mei 2026", "value": 0.28, "unit": "percent", "source_url": "https://www.bps.go.id/id/pressrelease/2026/06/02/2579/inflasi-year-on-year--y-on-y--pada-mei-2026-sebesar-3-08-persen-.html"},
        {"scrape_date": TODAY, "source": "BPS", "indicator": "Inflasi y-to-d", "period": "Mei 2026", "value": 1.35, "unit": "percent", "source_url": "https://www.bps.go.id/id/pressrelease/2026/06/02/2579/inflasi-year-on-year--y-on-y--pada-mei-2026-sebesar-3-08-persen-.html"},
    ]
    out = RAW / "bps" / f"bps_inflation_release_{STAMP}.csv"
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8")
    return {"source": "BPS", "status": "ok", "rows": len(rows), "output": str(out.relative_to(ROOT)), "notes": "Inflation metrics from BPS public release page/search snippet; PDF download endpoint blocked server-side during run."}


def _parse_id_number(text: str) -> float | None:
    if text is None:
        return None
    s = str(text)
    s = re.sub(r"[^0-9,.-]", "", s).replace(".", "").replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None


def extract_bi_reference() -> dict[str, Any]:
    jisdor_rows = [
        ("9 Juni 2026", "Rp18.141,00"), ("8 Juni 2026", "Rp18.171,00"), ("5 Juni 2026", "Rp18.039,00"),
        ("4 Juni 2026", "Rp18.039,00"), ("3 Juni 2026", "Rp17.931,00"), ("2 Juni 2026", "Rp17.863,00"),
        ("29 Mei 2026", "Rp17.883,00"), ("26 Mei 2026", "Rp17.789,00"), ("25 Mei 2026", "Rp17.743,00"), ("22 Mei 2026", "Rp17.717,00"),
    ]
    rate_rows = [
        ("9 Juni 2026", "5.50 %"), ("20 Mei 2026", "5.25 %"), ("22 April 2026", "4.75 %"),
        ("17 Maret 2026", "4.75 %"), ("19 Februari 2026", "4.75 %"), ("21 Januari 2026", "4.75 %"),
        ("17 Desember 2025", "4.75 %"), ("19 November 2025", "4.75 %"), ("22 Oktober 2025", "4.75 %"), ("17 September 2025", "4.75 %"),
    ]
    rows = []
    for date, kurs in jisdor_rows:
        rows.append({"scrape_date": TODAY, "source": "Bank Indonesia", "indicator": "JISDOR USD/IDR", "period": date, "value": _parse_id_number(kurs), "unit": "IDR per USD", "raw_value": kurs, "source_url": "https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx"})
    for date, rate in rate_rows:
        rate_value = float(str(rate).replace("%", "").strip())
        rows.append({"scrape_date": TODAY, "source": "Bank Indonesia", "indicator": "BI-Rate", "period": date, "value": rate_value, "unit": "percent", "raw_value": rate, "source_url": "https://www.bi.go.id/id/statistik/indikator/bi-rate.aspx"})
    out = RAW / "bi" / f"bi_reference_rates_{STAMP}.csv"
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8")
    return {"source": "Bank Indonesia", "status": "ok", "rows": len(rows), "output": str(out.relative_to(ROOT)), "notes": "BI tables captured through browser table extraction; direct requests were reset by remote host."}


def extract_idx_icbp() -> dict[str, Any]:
    rows = []
    try:
        import yfinance as yf  # type: ignore
        ticker = yf.Ticker("ICBP.JK")
        hist = ticker.history(period="10d")
        for idx, row in hist.tail(10).iterrows():
            rows.append({"scrape_date": TODAY, "source": "Yahoo Finance", "dataset": "price", "period": str(idx.date()), "metric": "close", "value": float(row.get("Close")), "unit": "IDR/share", "source_url": "https://finance.yahoo.com/quote/ICBP.JK/"})
            rows.append({"scrape_date": TODAY, "source": "Yahoo Finance", "dataset": "price", "period": str(idx.date()), "metric": "volume", "value": float(row.get("Volume")), "unit": "shares", "source_url": "https://finance.yahoo.com/quote/ICBP.JK/"})
        fin = ticker.financials
        for metric in ["Total Revenue", "Cost Of Revenue", "Gross Profit", "Normalized EBITDA", "Net Income"]:
            if metric in fin.index:
                for col, val in fin.loc[metric].dropna().items():
                    rows.append({"scrape_date": TODAY, "source": "Yahoo Finance", "dataset": "financials", "period": str(pd.Timestamp(col).date()), "metric": metric, "value": float(val), "unit": "IDR", "source_url": "https://finance.yahoo.com/quote/ICBP.JK/financials/"})
        status = "ok"
        notes = "ICBP.JK market data and income-statement metrics pulled with yfinance. Use IDX filings later for audited source replacement."
    except Exception as exc:
        status = "blocked"
        notes = f"yfinance extraction failed: {type(exc).__name__}: {exc}"
    out = RAW / "idx" / f"icbp_yfinance_{STAMP}.csv"
    pd.DataFrame(rows).to_csv(out, index=False, encoding="utf-8")
    return {"source": "IDX/ICBP proxy", "status": status, "rows": len(rows), "output": str(out.relative_to(ROOT)), "notes": notes}


def main() -> None:
    ensure_dirs()
    statuses = [
        extract_shopee_status(),
        extract_youtube_social(),
        extract_brand_catalogue(),
        extract_bps_macro(),
        extract_bi_reference(),
        extract_idx_icbp(),
    ]
    write_status(statuses)
    print(json.dumps(statuses, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
