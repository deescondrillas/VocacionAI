#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Recomendador determinista: coseno entre vectores RIASEC centrados (perfil del alumno vs. carrera)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from pydantic import BaseModel

from config import (CAREER_TOP_LETTERS, CAREERS_FILE, CAREERS_RIASEC_FILE, COMMON_PROFILE_LETTERS,
                    MIN_SUGGEST_SIMILARITY, N_SUGGESTED_CAREERS_MAX, N_SUGGESTED_CAREERS_MIN,
                    PILOT_CAREERS, RIASEC, SIMILARITY_DECIMALS)
from core.interest_test import RiasecProfile


class CareerMatch(BaseModel):
    clave: str
    nombre: str
    escuela: str
    similitud: float
    letras_comunes: list[str]
    tiene_ruta: bool


class Recommendation(BaseModel):
    careers: list[CareerMatch]
    flat_profile: bool


def cos_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Coseno entre dos vectores (idea de cos_similarity en A01739410_Embeddings.ipynb)."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom else 0.0


def _center(v: np.ndarray) -> np.ndarray:
    # O*NET (1-7) comparte una línea base alta: sin centrar, el coseno casi no discrimina.
    return v - v.mean()


def load_career_vectors() -> pd.DataFrame:
    """Une careers_riasec.csv con nombre y escuela de careers.csv (una fila por carrera)."""
    careers = pd.read_csv(CAREERS_FILE, dtype=str)[["clave", "nombre", "escuela"]]
    riasec = pd.read_csv(CAREERS_RIASEC_FILE, dtype={"clave": str})[["clave", *RIASEC]]
    return careers.merge(riasec, on="clave", how="left")


def all_careers() -> list[tuple[str, str]]:
    """(clave, nombre) de todas las carreras, ordenadas por nombre, para el selector."""
    df = load_career_vectors()
    return sorted(zip(df["clave"], df["nombre"]), key=lambda t: t[1])


def recommend(profile: RiasecProfile) -> Recommendation:
    """Sugiere de N_SUGGESTED_CAREERS_MIN a N_SUGGESTED_CAREERS_MAX carreras; perfil plano → sin sugerencias."""
    if profile.is_flat():
        return Recommendation(careers=[], flat_profile=True)
    df = load_career_vectors().dropna(subset=list(RIASEC))
    user = _center(np.array(profile.as_vector()))
    user_letters = list(profile.code(COMMON_PROFILE_LETTERS))
    rows = []
    for r in df.itertuples(index=False):
        vec = np.array([getattr(r, a) for a in RIASEC], dtype=float)
        top = sorted(RIASEC, key=lambda a: (-getattr(r, a), RIASEC.index(a)))[:CAREER_TOP_LETTERS]
        rows.append(CareerMatch(
            clave=r.clave, nombre=r.nombre, escuela=r.escuela,
            similitud=round(cos_similarity(user, _center(vec)), SIMILARITY_DECIMALS),
            letras_comunes=[a for a in user_letters if a in top],
            tiene_ruta=r.clave in PILOT_CAREERS))
    rows.sort(key=lambda m: (-m.similitud, m.clave))
    top_n = rows[:N_SUGGESTED_CAREERS_MAX]
    kept = [m for m in top_n if m.similitud >= MIN_SUGGEST_SIMILARITY]
    return Recommendation(careers=kept if len(kept) >= N_SUGGESTED_CAREERS_MIN else top_n[:N_SUGGESTED_CAREERS_MIN],
                          flat_profile=False)


def _rank(profile: RiasecProfile, clave: str) -> str:
    """Posición y similitud de una carrera en el ranking completo (para el reporte)."""
    df = load_career_vectors().dropna(subset=list(RIASEC))
    user = _center(np.array(profile.as_vector()))
    sims = sorted(((-round(cos_similarity(user, _center(r[list(RIASEC)].to_numpy(float))), SIMILARITY_DECIMALS), r["clave"])
                   for _, r in df.iterrows()))
    pos = next(i for i, (_, c) in enumerate(sims, 1) if c == clave)
    return f"#{pos} de {len(sims)} (sim {-sims[pos - 1][0]})"


if __name__ == "__main__":
    def mk(**kw: int) -> RiasecProfile:
        return RiasecProfile(**{a: kw.get(a, 9) for a in RIASEC})

    cases = [("1. I/C sintético", mk(I=25, C=22, R=8, A=8, S=9, E=10), "ITC"),
             ("2. A puro", mk(A=25, R=8, I=8, S=8, E=8, C=8), "LDI"),
             ("3. E/S", mk(E=25, S=22, R=8, I=8, A=9, C=9), "LED")]
    for title, prof, clave in cases:
        rec = recommend(prof)
        claves = [m.clave for m in rec.careers]
        print(f"{title} (código {prof.code()}): {'OK' if clave in claves else 'FALLA'}; {clave} {_rank(prof, clave)}")
        print("   ", claves)
    ir = mk(R=22, I=25, A=8, S=9, E=10, C=9)
    print(f"1b. I/R sintético (informativo, sin pass/fail; limitación documentada): ITC {_rank(ir, 'ITC')}")
    print("   ", [m.clave for m in recommend(ir).careers])
    flat = recommend(mk(**{a: 15 for a in RIASEC}))
    print(f"4. Perfil plano: {'OK' if flat.flat_profile and not flat.careers else 'FALLA'}")
    print("5. Un área dominante:")
    for a in RIASEC:
        prof = mk(**{a: 25}) if False else RiasecProfile(**{x: (25 if x == a else 8) for x in RIASEC})
        print(f"   {a}:", [(m.clave, m.similitud) for m in recommend(prof).careers])
