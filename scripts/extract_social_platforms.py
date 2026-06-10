"""Extract additional public social-media discovery signals.

Platforms requested: TikTok, X/Twitter, Instagram, Threads, Facebook.

Data-integrity rule:
- Without platform API credentials/login, this script does NOT pretend to scrape full
  timelines/comments. It collects public search-result snippets and URLs through DDGS,
  then records direct platform probe status as blocker evidence.
- Rows are useful as discovery/social signal seeds for the dashboard and for deciding
  which platform deserves deeper compliant API/session work later.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

try:
    import requests
except Exception:  # pragma: no cover
    requests = None  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SOCIAL_DIR = RAW / "social"
STATUS_DIR = RAW / "status"
TODAY = datetime.now().strftime("%Y-%m-%d")
STAMP = datetime.now().strftime("%Y%m%d")

PLATFORMS = {
    "TikTok": {
        "domains": ["tiktok.com"],
        "probe_url": "https://www.tiktok.com/search?q=indomie%20mahal",
    },
    "X/Twitter": {
        "domains": ["x.com", "twitter.com"],
        "probe_url": "https://x.com/search?q=indomie%20mahal&src=typed_query",
    },
    "Instagram": {
        "domains": ["instagram.com"],
        "probe_url": "https://www.instagram.com/explore/search/keyword/?q=indomie%20mahal",
    },
    "Threads": {
        "domains": ["threads.net"],
        "probe_url": "https://www.threads.net/search?q=indomie%20mahal",
    },
    "Facebook": {
        "domains": ["facebook.com", "m.facebook.com"],
        "probe_url": "https://www.facebook.com/search/posts?q=indomie%20mahal",
    },
}

QUERY_THEMES = [
    "indomie mahal",
    "harga indomie naik",
    "indomie harga naik",
    "mie instan mahal indomie",
    "indomie shrinkflation",
    "indomie rupiah gandum mahal",
]


def sentiment_label(text: object) -> str:
    s = str(text or "").lower()
    negative = ["mahal", "naik", "kemahalan", "kecil", "menyusut", "shrink", "inflasi", "berat", "turun", "anjlok"]
    positive = ["murah", "enak", "favorit", "promo", "hemat", "worth", "dicari"]
    neg = sum(1 for w in negative if w in s)
    pos = sum(1 for w in positive if w in s)
    if neg > pos:
        return "price_pain"
    if pos > neg:
        return "positive_or_value"
    return "neutral_or_unclear"


def clean_url(url: str) -> str:
    # DDGS may return already-clean URLs. Keep only stable URL before common trackers.
    return str(url or "").split("?utm_")[0]


def ddgs_search(query: str, max_results: int = 8) -> list[dict[str, Any]]:
    from ddgs import DDGS  # type: ignore

    with DDGS() as ddgs:
        return list(ddgs.text(query, max_results=max_results))


def collect_discovery_rows(max_results_per_query: int = 8) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    status_rows: list[dict[str, Any]] = []
    for platform, cfg in PLATFORMS.items():
        for domain in cfg["domains"]:
            for theme in QUERY_THEMES:
                query = f"site:{domain} {theme}"
                try:
                    results = ddgs_search(query, max_results=max_results_per_query)
                    status_rows.append({
                        "scrape_date": TODAY,
                        "platform": platform,
                        "method": "ddgs_public_search",
                        "query": query,
                        "status": "ok",
                        "rows_returned": len(results),
                        "notes": "Public search-result snippets; not full platform timeline/comment scraping.",
                    })
                except Exception as exc:
                    results = []
                    status_rows.append({
                        "scrape_date": TODAY,
                        "platform": platform,
                        "method": "ddgs_public_search",
                        "query": query,
                        "status": "error",
                        "rows_returned": 0,
                        "notes": f"{type(exc).__name__}: {exc}",
                    })
                for pos, item in enumerate(results, start=1):
                    title = item.get("title") or ""
                    body = item.get("body") or ""
                    url = clean_url(item.get("href") or item.get("url") or "")
                    text = f"{title} {body}".strip()
                    rows.append({
                        "scrape_date": TODAY,
                        "platform": platform,
                        "source_domain": domain,
                        "record_type": "search_result",
                        "source_method": "ddgs_public_search",
                        "source_query": query,
                        "position": pos,
                        "title": title,
                        "url": url,
                        "text": body,
                        "sentiment_label": sentiment_label(text),
                    })
                time.sleep(0.35)
    df = pd.DataFrame(rows)
    if not df.empty:
        df["_dedupe"] = (
            df["platform"].astype(str) + "|" + df["url"].astype(str).str.lower() + "|" + df["title"].astype(str).str.lower()
        )
        df = df.drop_duplicates("_dedupe", keep="first").drop(columns=["_dedupe"])
    return df, status_rows


def probe_platforms() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if requests is None:
        return [{
            "scrape_date": TODAY,
            "platform": "ALL",
            "method": "direct_probe",
            "url": "",
            "http_status": "ERROR",
            "response_sample": "requests unavailable",
        }]
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "id,en;q=0.9"}
    for platform, cfg in PLATFORMS.items():
        url = cfg["probe_url"]
        try:
            r = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
            sample = re.sub(r"\s+", " ", r.text[:300])
            rows.append({
                "scrape_date": TODAY,
                "platform": platform,
                "method": "direct_probe",
                "url": url,
                "http_status": r.status_code,
                "final_url": r.url,
                "response_sample": sample,
            })
        except Exception as exc:
            rows.append({
                "scrape_date": TODAY,
                "platform": platform,
                "method": "direct_probe",
                "url": url,
                "http_status": "ERROR",
                "final_url": "",
                "response_sample": f"{type(exc).__name__}: {exc}",
            })
    return rows


def main() -> None:
    SOCIAL_DIR.mkdir(parents=True, exist_ok=True)
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    df, search_status = collect_discovery_rows()
    out = SOCIAL_DIR / f"social_platform_discovery_{STAMP}.csv"
    df.to_csv(out, index=False, encoding="utf-8")

    probe_rows = probe_platforms()
    probe_out = STATUS_DIR / f"social_platform_probe_{STAMP}.csv"
    pd.DataFrame(probe_rows).to_csv(probe_out, index=False, encoding="utf-8")

    status_out = STATUS_DIR / f"social_platform_search_status_{STAMP}.csv"
    pd.DataFrame(search_status).to_csv(status_out, index=False, encoding="utf-8")

    summary = {
        "output": str(out.relative_to(ROOT)),
        "rows": int(len(df)),
        "by_platform": df["platform"].value_counts().to_dict() if not df.empty else {},
        "by_label": df["sentiment_label"].value_counts().to_dict() if not df.empty else {},
        "probe_output": str(probe_out.relative_to(ROOT)),
        "status_output": str(status_out.relative_to(ROOT)),
        "note": "Public search discovery only; full comments/timelines generally require platform APIs/login and are not fabricated.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
