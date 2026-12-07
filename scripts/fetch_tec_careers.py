#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Descarga el índice de planes de estudio del Tec y genera data/careers.csv."""

import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from config import CAREERS_FILE, ENGLISH_PROGRAM_PREFIXES, EXCLUDE_ENGLISH_PROGRAMS, EXPLORATION_MARK, HTTP_TIMEOUT_S, HTTP_USER_AGENT, RAW_DIR, TEC_PLANS_FILE, TEC_PLANS_URL


class PlansParser(HTMLParser):
    """Recorre el HTML y arma filas (clave, nombre, escuela, cip) sin ejecutar nada."""

    def __init__(self):
        super().__init__()
        self.school = ""
        self.rows = []
        self._tag = None
        self._cells = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in ("h4", "h5"):
            self._tag, self._buf = tag, []
        elif tag == "tr":
            self._cells = []
        elif tag == "td" and self._cells is not None:
            self._tag, self._buf = "td", []

    def handle_data(self, data):
        if self._tag:
            self._buf.append(data)

    def handle_endtag(self, tag):
        text = " ".join("".join(self._buf).split())
        if tag in ("h4", "h5") and self._tag in ("h4", "h5"):
            if text.startswith("Escuela de"):
                self.school = text
            self._tag = None
        elif tag == "td" and self._tag == "td":
            self._cells.append(text)
            self._tag = None
        elif tag == "tr" and self._cells is not None:
            if len(self._cells) == 4:
                _, key, cip, name = self._cells
                self.rows.append((key, name, self.school, cip))
            self._cells = None


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = TEC_PLANS_FILE
    if not raw_path.exists():
        req = urllib.request.Request(TEC_PLANS_URL, headers=HTTP_USER_AGENT)
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            raw_path.write_bytes(resp.read())

    parser = PlansParser()
    parser.feed(raw_path.read_text(encoding="utf-8", errors="replace"))
    df = pd.DataFrame(parser.rows, columns=["clave", "nombre", "escuela", "cip"], dtype=str)
    df = df[~df["nombre"].str.contains(EXPLORATION_MARK)].copy()
    if EXCLUDE_ENGLISH_PROGRAMS:
        df = df[~df["nombre"].str.startswith(ENGLISH_PROGRAM_PREFIXES)].copy()
    df["cip"] = df["cip"].str.replace(r"^(\d{2})(\d{4})$", r"\1.\2", regex=True)
    if not df["cip"].str.fullmatch(r"\d{2}\.\d{4}").all():
        raise ValueError("CIP con formato inesperado")
    if df["clave"].duplicated().any():
        raise ValueError("Claves duplicadas")
    df.to_csv(CAREERS_FILE, index=False, encoding="utf-8")
    print(f"{len(df)} carreras -> {CAREERS_FILE}")


if __name__ == "__main__":
    main()
