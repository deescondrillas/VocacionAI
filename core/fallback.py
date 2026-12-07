#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Reglas deterministas de la ruta, sin LLM: puntaje por carreras compartidas, ruta de respaldo y lista corta.

La lista corta son las habilidades candidatas del agente: las reglas aseguran la relevancia (etiquetas del catálogo
y orden de las carreras); la IA solo elige, ordena y justifica dentro de esta lista.
"""

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

import config
from core.catalog import load_skills, skill_graph, truncate_words
from core.recommender import all_careers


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


# --- Lista corta del agente ---
def _row(node: dict, careers: list[str]) -> dict:
    return {"id": node["id"], "nombre": node["nombre"], "tipo": node["tipo"], "nivel": node["nivel"],
            "prerrequisitos": list(node["prerrequisitos"]),
            "carreras": [c for c in careers if c in node["carreras"]],
            "descripcion_corta": _first_sentence(node["descripcion"])}


def build_shortlist(careers: list[str], states: dict) -> list[dict]:
    """Candidatas (hasta SHORTLIST_SIZE, más prerrequisitos faltantes) para la lista de carreras del alumno."""
    skills = load_skills()
    alive = {s for s in skills if states.get(s) != config.MASTERED_STATE}
    chosen: list[str] = []

    def soft_count() -> int:
        return sum(skills[s]["tipo"] == "blanda" for s in chosen)

    def add(sid: str) -> bool:
        if sid in chosen or sid not in alive or len(chosen) >= config.SHORTLIST_SIZE:
            return False
        if skills[sid]["tipo"] == "blanda" and soft_count() >= config.SHORTLIST_MAX_SOFT:
            return False
        chosen.append(sid)
        return True

    first = careers[0] if careers else None
    if first in config.PILOT_CAREERS:
        top = sorted((s for s in alive if first in skills[s]["carreras"] and skills[s]["tipo"] == "académica"),
                     key=lambda s: specificity_key(skills[s], first))
        for sid in top[:config.SHORTLIST_TOP_ACADEMIC]:
            add(sid)
    if any(c in config.PILOT_CAREERS for c in careers):
        for sid in rank_skills(careers, states):  # puntaje por posición; las blandas ligadas a más carreras puntúan más
            add(sid)
    else:
        for sid in sorted((s for s in alive if skills[s]["tipo"] == "blanda"), key=lambda s: (skills[s]["nivel"], s)):
            add(sid)
        for sid in sorted((s for s in alive if skills[s]["tipo"] == "académica" and not skills[s]["carreras"]
                           and skills[s]["nivel"] <= config.GENERAL_MAX_LEVEL), key=lambda s: (skills[s]["nivel"], s)):
            add(sid)
    limit = config.SHORTLIST_SIZE + config.SHORTLIST_PREREQ_SLACK
    for sid in list(chosen):  # prerrequisitos directos faltantes de las académicas elegidas
        if skills[sid]["tipo"] != "académica":
            continue
        for pre in skills[sid]["prerrequisitos"]:
            if pre in alive and pre not in chosen and len(chosen) < limit:
                chosen.append(pre)
    return [_row(skills[s], careers) for s in chosen]


def expand_route(route_ids: list[str], careers: list[str], states: dict) -> tuple[list[str], list[str], list[str]]:
    """Completa la ruta hasta ROUTE_TARGET_TOTAL con cuotas de blandas y académicas (determinista, sin LLM).

    Primero cubre la cuota que falte y luego el resto; candidatas: lista corta en su orden, luego `rank_skills`
    y por último el resto del catálogo por nivel. Nunca agrega dominadas ni repetidas.
    Devuelve (ids ordenados topológicamente con el orden del modelo como desempate, ids agregados, notas)."""
    skills = load_skills()
    ids = list(route_ids)
    candidates = [r["id"] for r in build_shortlist(careers, states)] + rank_skills(careers, states) \
        + sorted(skills, key=lambda s: (skills[s]["nivel"], s))
    seen = set(ids)
    pool = [s for s in dict.fromkeys(candidates) if s not in seen and states.get(s) != config.MASTERED_STATE]
    added: list[str] = []
    while len(ids) < config.ROUTE_TARGET_TOTAL and pool:
        soft = sum(skills[s]["tipo"] == "blanda" for s in ids)
        academic = sum(skills[s]["tipo"] == "académica" for s in ids)
        want = "blanda" if soft < config.MIN_SOFT_IN_ROUTE else "académica" if academic < config.MIN_ACADEMIC_IN_ROUTE else None
        pick = next((s for s in pool if want is None or skills[s]["tipo"] == want), pool[0])
        pool.remove(pick)
        ids.append(pick)
        added.append(pick)
    notes = []
    soft = sum(skills[s]["tipo"] == "blanda" for s in ids)
    academic = sum(skills[s]["tipo"] == "académica" for s in ids)
    if soft < config.MIN_SOFT_IN_ROUTE:
        notes.append(f"cuota de blandas no cumplida: {soft}/{config.MIN_SOFT_IN_ROUTE}")
    if academic < config.MIN_ACADEMIC_IN_ROUTE:
        notes.append(f"cuota de académicas no cumplida: {academic}/{config.MIN_ACADEMIC_IN_ROUTE}")
    if len(ids) < config.ROUTE_TARGET_TOTAL:
        notes.append(f"ruta de {len(ids)} habilidades: el catálogo no alcanzó para {config.ROUTE_TARGET_TOTAL}")
    position = {sid: i for i, sid in enumerate(ids)}
    order = list(nx.lexicographical_topological_sort(skill_graph(skills).subgraph(ids), key=position.get))
    return order, added, notes


if __name__ == "__main__":
    for careers in (["ITC", "IDM", "IMD"], ["LDI", "LAD", "LC"], ["LED", "LEI", "LLE"], ["LDO", "LTP", "LEM"], ["MC", "ITC"]):
        rows = build_shortlist(careers, {})
        print(careers, len(rows), [r["id"] for r in rows])
    print([r["id"] for r in build_shortlist(["ITC"], {"MAT-01": "dominada", "MAT-02": "dominada"})])
