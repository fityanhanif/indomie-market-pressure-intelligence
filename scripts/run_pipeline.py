"""Run Indomie Affordability Index pipeline.

Usage:
  python scripts/run_pipeline.py --stage extract
  python scripts/run_pipeline.py --stage transform
  python scripts/run_pipeline.py --stage marts
  python scripts/run_pipeline.py --stage full
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def run(script: str) -> None:
    cmd = [sys.executable, str(SCRIPTS / script)]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def run_node(script: str) -> None:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required for logged-in browser social scraping")
    cmd = [node, str(SCRIPTS / script)]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["extract", "transform", "marts", "full"], default="full")
    parser.add_argument(
        "--include-browser-social",
        action="store_true",
        help="Also scrape visible social search pages through the user's logged-in Chrome session via BYOB.",
    )
    args = parser.parse_args()

    if args.stage in ["extract", "full"]:
        run("extract_ecommerce.py")
        run("extract_multi_source.py")
        run("extract_social_platforms.py")
        if args.include_browser_social:
            run_node("extract_loggedin_social_browser.mjs")
        run("extract_historical_timeseries.py")
    if args.stage in ["transform", "full"]:
        run("transform_products.py")
    if args.stage in ["marts", "full"]:
        run("build_marts.py")


if __name__ == "__main__":
    main()
