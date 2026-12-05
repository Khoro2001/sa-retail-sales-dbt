"""Download the latest Stats SA retail trade sales time series (P6242.1).

Stats SA publishes a new ZIP every month and the file name ends in the reference month
(e.g. ..._202609.zip), so we try the most recent months until one exists.
"""
from __future__ import annotations

import io
import logging
import shutil
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://www.statssa.gov.za/timeseriesdata/{kind}/"
NAME = "P6242.1 Retail trade sales (New time series) from January 2002_{ym}.zip"


def candidate_months(n: int = 8) -> list[str]:
    y, m = date.today().year, date.today().month
    out = []
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(f"{y}{m:02d}")
    return out


def download(kind: str = "Excel") -> tuple[str, bytes]:
    session = requests.Session()
    session.headers["User-Agent"] = "sa-retail-sales-dbt (portfolio project)"
    for ym in candidate_months():
        url = BASE.format(kind=kind) + quote(NAME.format(ym=ym))
        resp = session.get(url, timeout=120)
        if resp.status_code == 200 and resp.content[:2] == b"PK":
            log.info("Found %s release for %s", kind, ym)
            return ym, resp.content
        log.info("No %s file for %s (HTTP %s)", kind, ym, resp.status_code)
    raise RuntimeError("No Stats SA retail release found in the last 8 months")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    RAW.mkdir(parents=True, exist_ok=True)
    for kind in ("Excel", "Ascii"):
        ym, content = download(kind)
        target = RAW / kind.lower()
        shutil.rmtree(target, ignore_errors=True)  # replace the previous release completely
        target.mkdir(parents=True)
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            for member in zf.namelist():
                log.info("%s contains %s (%s bytes)", kind, member, zf.getinfo(member).file_size)
            zf.extractall(target)
        (RAW / "release.txt").write_text(ym + "\n")


if __name__ == "__main__":
    main()
