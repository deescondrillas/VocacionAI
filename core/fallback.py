#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Ruta de habilidades por reglas, sin LLM: puntaje por carreras compartidas y orden topológico."""

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

import config
from core.catalog import load_skills, skill_graph
from core.recommender import all_careers
from core.text import truncate_words


def _scores(careers: list[str], states: dict, skills: dict[str, dict]) -> dict[str, float]:
    """Puntaje de cada habilidad no dominada: Σ 1/(p+1) por carrera con etiqueta piloto,
    y FALLBACK_SOFT_WEIGHT/(p+1) por carrera sin piloto si la habilidad es blanda."""
    scores = {}
    for sid, node in skills.items():
        if states.get(sid) == config.MASTERED_STATE:
            continue
        total = 0.0
        for p, c in enumerate(careers):
            if c in node["carreras"]:
                total += 1 / (p + 1)
            elif c not in config.PILOT_CAREERS and node["tipo"] == "blanda":
                total += config.FALLBACK_SOFT_WEIGHT / (p + 1)
        scores[sid] = total
    return scores


@lru_cache(maxsize=None)
def discipline_codes(career: str) -> frozenset[str]:
    """Códigos de competencias disciplinares propias de la carrera (sin las de Educación General)."""
    comp = json.loads(config.TEC_COMPETENCIES_FILE.read_text(encoding="utf-8"))
    return frozenset(c["codigo"] for c in comp["disciplinares"].get(career, [])
                     if config.GENERAL_EDUCATION_MARK not in c["area"])


def specificity_key(node: dict, career: str) -> tuple:
    """Orden de las habilidades de una carrera: más códigos disciplinares de ella, menos pilotos ligados, menor nivel, id."""
    shared = len(discipline_codes(career) & set(node.get("competencias_tec", [])))
    return (-shared, len(node["carreras"]), node["nivel"], node["id"])


def rank_skills(request_careers: list[str], states: dict) -> list[str]:
    """Ids no dominados ordenados por puntaje descendente; desempate: menor nivel, luego id."""
    skills = load_skills()
    scores = _scores(request_careers, states, skills)
    return sorted(scores, key=lambda s: (-scores[s], skills[s]["nivel"], s))


def _first_sentence(text: str) -> str:
    return re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]


def skill_entry(skill_id: str, careers: list[str], skills: dict[str, dict] | None = None) -> dict:
    """Entrada de ruta (sin prioridad definitiva) con motivo de plantilla, anclada al catálogo."""
    skills = skills or load_skills()
    node = skills[skill_id]
    names = dict(all_careers())
    tagged = [c for c in careers if c in node["carreras"]]
    if not tagged and node["tipo"] == "blanda":
        tagged = [c for c in careers if c not in config.PILOT_CAREERS]
    tagged = tagged or careers[:1]
    reason = config.FALLBACK_REASON.format(carreras=", ".join(names.get(c, c) for c in tagged),
                                           descripcion=_first_sentence(node["descripcion"]))
    return {"id": skill_id, "prioridad": 1, "carreras": tagged, "motivo": truncate_words(reason, config.REASON_MAX_CHARS)}


def fallback_route(careers: list[str], states: dict) -> dict:
    """Ruta por reglas como dict {habilidades, resumen} (el llamador la valida como SkillRoute)."""
    skills = load_skills()
    scores = _scores(careers, states, skills)
    ranked = rank_skills(careers, states)
    def pick(kind: str, n: int) -> list[str]:
        pool = [s for s in ranked if skills[s]["tipo"] == kind]
        top = [s for s in pool if scores[s] > 0][:n]
        if len(top) < n:  # relleno: las generales sin etiqueta, por nivel ascendente
            general = sorted((s for s in pool if scores[s] == 0 and not skills[s]["carreras"]),
                             key=lambda s: (skills[s]["nivel"], s))
            others = [s for s in pool if s not in top and s not in general and scores[s] == 0]
            top += (general + others)[:n - len(top)]
        return top

    picked = set(pick("académica", config.FALLBACK_ACADEMIC) + pick("blanda", config.FALLBACK_SOFT))
    chosen = [s for s in ranked if s in picked]
    position = {sid: i for i, sid in enumerate(chosen)}
    order = list(nx.lexicographical_topological_sort(skill_graph(skills).subgraph(chosen), key=position.get))
    items = []
    for i, sid in enumerate(order, 1):
        entry = skill_entry(sid, careers, skills)
        entry["prioridad"] = i
        items.append(entry)
    return {"habilidades": items, "resumen": config.FALLBACK_SUMMARY}
