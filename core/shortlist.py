#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Lista corta curada de habilidades candidatas para el agente (determinista, sin LLM).

Las reglas aseguran la relevancia (etiquetas del catálogo y orden de las carreras); la IA solo elige,
ordena y justifica dentro de esta lista.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

import config
from core.catalog import load_skills, skill_graph
from core.fallback import _first_sentence, rank_skills, specificity_key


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
