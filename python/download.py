"""Download the Olist Brazilian e-commerce dataset (Kaggle, CC BY-NC-SA 4.0) into data/raw.

Kaggle serves public datasets without an API key at this endpoint. If that ever
changes, download the zip from
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce and unzip it into data/raw.

Run:  python python/download.py
"""
from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": "supply-chain-kpi-dashboard"})
    with urllib.request.urlopen(req) as r:
        blob = r.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            if name.endswith(".csv") and "/" not in name:
                (RAW / name).write_bytes(z.read(name))
                print(f"{name:45s} {z.getinfo(name).file_size / 1e6:6.1f} MB")


if __name__ == "__main__":
    main()
