from __future__ import annotations

import zipfile
from pathlib import Path

import requests

from .paths import RAW_DIR

SWUFE_ZIP_URL = "https://jwc.swufe.edu.cn/__local/D/73/5F/5B57901AAC6C1EF0E7E6716A7CB_84F36B39_E34A33.zip"
SWUFE_PRINCIPLES_URL = "https://jwc.swufe.edu.cn/__local/5/37/54/E7AF32FA886DD32DA6366E413E4_693C44DF_7FA05.pdf"
SUFE_PDF_URL = "https://gongkai.sufe.edu.cn/_upload/article/files/bf/62/fc69ede240caa4aacb7df37e4f1a/effb93c6-f5df-4899-b57f-a4e60bb584ad.pdf"


def _download(url: str, output: Path) -> None:
    if output.exists() and output.stat().st_size > 0:
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://jwc.swufe.edu.cn/info/1005/37211.htm",
    }
    with requests.get(url, headers=headers, stream=True, timeout=(15, 180)) as response:
        response.raise_for_status()
        with output.open("wb") as fp:
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if chunk:
                    fp.write(chunk)


def ensure_raw_data() -> None:
    swufe_dir = RAW_DIR / "swufe"
    sufe_dir = RAW_DIR / "sufe"
    swufe_zip = swufe_dir / "swufe_2025_plans.zip"
    _download(SWUFE_ZIP_URL, swufe_zip)
    _download(SWUFE_PRINCIPLES_URL, swufe_dir / "swufe_2025_principles.pdf")
    _download(SUFE_PDF_URL, sufe_dir / "sufe_undergraduate_plans.pdf")

    unzip_dir = swufe_dir / "unzipped"
    target_pdf = list(unzip_dir.rglob("*计算机类*.pdf")) if unzip_dir.exists() else []
    if not target_pdf:
        unzip_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(swufe_zip) as zf:
            zf.extractall(unzip_dir)


def main() -> None:
    ensure_raw_data()
    print("raw data ready")


if __name__ == "__main__":
    main()
