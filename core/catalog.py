#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Acceso al catálogo de habilidades: carga, grafo de prerrequisitos y validación de orden."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

from config import SKILLS_FILE

ELLIPSIS = "…"


def truncate_words(text: str, max_chars: int) -> str:
    """Recorta `text` a `max_chars` (incluida la elipsis) sin partir palabras; si cabe completo, lo devuelve igual."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars - len(ELLIPSIS)]
    if not text[len(cut)].isspace():  # el corte cayó dentro de una palabra: se retrocede al espacio anterior
        head, sep, _ = cut.rpartition(" ")
        cut = head if sep else cut
    return cut.rstrip(" ,;:.-") + ELLIPSIS


def load_skills(path: Path = SKILLS_FILE) -> dict[str, dict]:
    """Carga data/skills.json y devuelve {id: nodo}. Si el archivo falta, lanza FileNotFoundError."""
    nodes = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(nodes, dict):  # tolera {"habilidades": [...]}
        nodes = next(v for v in nodes.values() if isinstance(v, list))
    return {n["id"]: n for n in nodes}


def skill_graph(skills: dict[str, dict]) -> nx.DiGraph:
    """Grafo dirigido con arista prerrequisito -> habilidad. Ignora prerrequisitos inexistentes."""
    graph = nx.DiGraph()
    graph.add_nodes_from(skills)
    for sid, node in skills.items():
        for pre in node.get("prerrequisitos", []):
            if pre in skills:
                graph.add_edge(pre, sid)
    return graph


def topological_violations(route_ids: list[str], skills: dict[str, dict]) -> list[str]:
    """Errores de una ruta: ids inexistentes y habilidades puestas antes de un prerrequisito suyo.

    Un prerrequisito que no está en la ruta no es violación (el alumno ya lo domina).
    """
    errors = [f"id inexistente: {sid}" for sid in route_ids if sid not in skills]
    position = {sid: i for i, sid in enumerate(route_ids)}
    for sid in route_ids:
        if sid not in skills:
            continue
        for pre in skills[sid].get("prerrequisitos", []):
            if pre in position and position[pre] > position[sid]:
                errors.append(f"{sid} aparece antes de su prerrequisito {pre}")
    return errors
