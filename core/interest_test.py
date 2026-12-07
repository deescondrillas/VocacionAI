#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Test de intereses Mini-IP: carga de reactivos y puntuación RIASEC por suma de área."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel, Field

from config import (FLAT_PROFILE_RANGE, INTEREST_SCALE, INTEREST_TEST_FILE, ITEMS_PER_AREA,
                    N_INTEREST_ITEMS, PROFILE_CODE_LETTERS, RIASEC)

_SCORE_MIN = ITEMS_PER_AREA * min(INTEREST_SCALE)
_SCORE_MAX = ITEMS_PER_AREA * max(INTEREST_SCALE)


class RiasecProfile(BaseModel):
    """Puntaje por área RIASEC (suma de sus reactivos)."""

    R: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)
    I: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)
    A: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)
    S: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)
    E: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)
    C: int = Field(ge=_SCORE_MIN, le=_SCORE_MAX)

    def code(self, n: int = PROFILE_CODE_LETTERS) -> str:
        """Las n letras con mayor puntaje; el empate se rompe por el orden de RIASEC."""
        ranked = sorted(RIASEC, key=lambda a: (-getattr(self, a), RIASEC.index(a)))
        return "".join(ranked[:n])

    def as_vector(self) -> list[float]:
        """Puntajes en el orden de config.RIASEC."""
        return [float(getattr(self, a)) for a in RIASEC]

    def is_flat(self) -> bool:
        """Verdadero si el perfil casi no discrimina entre áreas."""
        v = self.as_vector()
        return max(v) - min(v) < FLAT_PROFILE_RANGE


def load_test(path: Path = INTEREST_TEST_FILE) -> dict:
    """Carga data/interest_test.json."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def score(answers: dict[str, int]) -> RiasecProfile:
    """Suma las respuestas (1 a 5) por área. Lanza ValueError si falta algún reactivo o un valor es inválido."""
    items = load_test()["reactivos"]
    ids = {it["id"] for it in items}
    missing = sorted(ids - set(answers))
    if missing:
        raise ValueError(f"Faltan respuestas: {', '.join(missing)} (se esperan {N_INTEREST_ITEMS}).")
    unknown = sorted(set(answers) - ids)
    if unknown:
        raise ValueError(f"Reactivos desconocidos: {', '.join(unknown)}.")
    bad = sorted(k for k, v in answers.items() if isinstance(v, bool) or v not in INTEREST_SCALE)
    if bad:
        raise ValueError(f"Respuestas fuera de la escala {INTEREST_SCALE}: {', '.join(bad)}.")
    totals = dict.fromkeys(RIASEC, 0)
    for it in items:
        totals[it["area"]] += answers[it["id"]]
    return RiasecProfile(**totals)
