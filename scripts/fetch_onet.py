#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Descarga a data/raw/ el crosswalk CIP2020→SOC2018 (NCES) y el archivo de intereses de O*NET."""

import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    CIP_SOC_FILE,
    CIP_SOC_URL,
    HTTP_TIMEOUT_S,
    HTTP_USER_AGENT,
    ONET_CSV_URL,
    ONET_INTERESTS_FILE,
    ONET_INTERESTS_NAMES,
    ONET_PAGE_URL,
    ONET_RELEASE_FILE,
    RAW_DIR,
)


def download(url, dest):
    req = urllib.request.Request(url, headers=HTTP_USER_AGENT)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
        dest.write_bytes(resp.read())


def latest_onet_release():
    """Devuelve la versión más reciente publicada, por ejemplo '31_0'."""
    req = urllib.request.Request(ONET_PAGE_URL, headers=HTTP_USER_AGENT)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    versions = {tuple(map(int, m)) for m in re.findall(r"db_(\d+)_(\d+)_csv", html)}
    if not versions:
        raise RuntimeError("No se encontró la versión de O*NET en la página")
    major, minor = max(versions)
    return f"{major}_{minor}"


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not CIP_SOC_FILE.exists():
        download(CIP_SOC_URL, CIP_SOC_FILE)
    print(f"Crosswalk -> {CIP_SOC_FILE}")

    if ONET_INTERESTS_FILE.exists() and ONET_RELEASE_FILE.exists():
        print(f"O*NET ya descargado -> {ONET_INTERESTS_FILE}")
        return

    version = latest_onet_release()
    for name in ONET_INTERESTS_NAMES:
        url = ONET_CSV_URL.format(v=version, name=name)
        try:
            download(url, ONET_INTERESTS_FILE)
        except urllib.error.HTTPError:
            continue
        ONET_RELEASE_FILE.write_text(f"{version}\n{url}\n", encoding="utf-8")
        print(f"O*NET {version} -> {ONET_INTERESTS_FILE} ({url})")
        return
    raise RuntimeError(f"No se encontró el archivo de intereses en O*NET {version}")


if __name__ == "__main__":
    main()
