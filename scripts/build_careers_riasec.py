#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Calcula el vector RIASEC de cada carrera: CIP → SOC → ocupaciones O*NET → promedio de intereses."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from config import (
    CAREERS_FILE,
    CAREERS_RIASEC_FILE,
    CIP_FAMILY_CHARS,
    CIP_OVERRIDES,
    CIP_SOC_FILE,
    CIP_SOC_SHEET,
    EXCLUDED_SOC_PREFIXES,
    NO_MATCH_SOC,
    ONET_INTERESTS_FILE,
    ONET_INTERESTS_SCALE,
    RIASEC,
    SOC_CHARS,
)


def load_interests():
    """Una fila por ocupación O*NET con columnas R, I, A, S, E, C."""
    df = pd.read_csv(ONET_INTERESTS_FILE, dtype=str)
    df = df[df["Scale ID"] == ONET_INTERESTS_SCALE].copy()
    df["value"] = pd.to_numeric(df["Data Value"], errors="raise")
    df["letter"] = df["Element Name"].str[0]
    wide = df.pivot_table(index="O*NET-SOC Code", columns="letter", values="value")
    if set(wide.columns) != set(RIASEC):
        raise ValueError(f"Elementos inesperados: {list(wide.columns)}")
    wide = wide[list(RIASEC)]
    wide["soc"] = wide.index.str[:SOC_CHARS]
    return wide[~wide["soc"].str.startswith(EXCLUDED_SOC_PREFIXES)]


def load_crosswalk():
    cw = pd.read_excel(CIP_SOC_FILE, sheet_name=CIP_SOC_SHEET, dtype=str)
    cw = cw[cw["SOC2018Code"] != NO_MATCH_SOC]
    return cw[["CIP2020Code", "SOC2018Code"]].drop_duplicates()


def career_vector(socs, interests):
    occ = interests[interests["soc"].isin(socs)]
    if occ.empty:
        return None
    return list(occ[list(RIASEC)].mean()) + [len(occ)]


def main():
    careers = pd.read_csv(CAREERS_FILE, dtype=str)
    interests = load_interests()
    cw = load_crosswalk()

    rows, missing, fallback = [], [], []
    for key, cip_tec in zip(careers["clave"], careers["cip"]):
        cip = CIP_OVERRIDES.get(key, cip_tec)
        vec = career_vector(cw.loc[cw["CIP2020Code"] == cip, "SOC2018Code"], interests)
        if vec is None:
            family = cw[cw["CIP2020Code"].str[:CIP_FAMILY_CHARS] == cip[:CIP_FAMILY_CHARS]]
            vec = career_vector(family["SOC2018Code"], interests)
            if vec is not None:
                fallback.append(key)
        if vec is None:
            missing.append(key)
            continue
        rows.append([key] + vec + [cip])

    out = pd.DataFrame(rows, columns=["clave", *RIASEC, "n_ocupaciones", "cip_usado"])
    out[list(RIASEC)] = out[list(RIASEC)].round(3)
    out.to_csv(CAREERS_RIASEC_FILE, index=False)
    print(f"{len(out)} carreras con RIASEC -> {CAREERS_RIASEC_FILE}")
    print(f"Con fallback de familia CIP: {fallback}")
    print(f"Sin RIASEC: {missing}")


if __name__ == "__main__":
    main()
