#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Herramientas del agente. Todas devuelven {"ok": True, "resultado": ...} o {"ok": False, "error": "..."}; nunca lanzan."""

import json
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx
from pydantic import BaseModel, Field, ValidationError

import config
from core import skill_index
from core.catalog import load_skills, skill_graph, topological_violations
from core.recommender import all_careers
from core.text import truncate_words


def _ok(result) -> dict:
    return {"ok": True, "resultado": result}


def _fail(message: str) -> dict:
    return {"ok": False, "error": message}


def _short(text: str, limit: int = config.COMPETENCY_DESC_MAX_CHARS) -> str:
    return truncate_words(text, limit)


def search_skills(consulta: str, k: int = config.RETRIEVAL_K, tipo: str | None = None,
                  ids: list[str] | None = None) -> dict:
    """Búsqueda semántica de habilidades en el catálogo (ChromaDB); `ids` (la lista corta) la restringe."""
    try:
        found = skill_index.search_skills(consulta, k=k, tipo=tipo, ids=ids)
    except Exception as exc:  # el índice puede faltar o los argumentos ser inválidos
        return _fail(f"No se pudo buscar habilidades: {exc}")
    keep = ("id", "nombre", "tipo", "nivel", "score")
    return _ok([{**{k: r[k] for k in keep}, "descripcion": _short(r["descripcion"], config.OBSERVATION_DESC_CHARS)}
                for r in found])


def career_competencies(clave: str) -> dict:
    """Competencias del Tec de una carrera: disciplinares propias (si las tiene) y transversales."""
    try:
        if clave not in {c for c, _ in all_careers()}:
            return _fail(f"Carrera inexistente: {clave!r}")
        competencies = json.loads(config.TEC_COMPETENCIES_FILE.read_text(encoding="utf-8"))
        cross = [{"nombre": c["nombre"], "descripcion": _short(c["descripcion"]), "tipo": "transversal"}
                 for c in competencies["transversales"]]
        own = [{"nombre": c["nombre"], "descripcion": _short(c["descripcion"]), "tipo": "disciplinar"}
               for c in competencies["disciplinares"].get(clave, [])
               if config.GENERAL_EDUCATION_MARK not in c["area"]]
        result = {"disciplinares": own, "transversales": cross}
        if clave not in config.PILOT_CAREERS:
            result["aviso"] = config.NON_PILOT_COMPETENCIES_NOTICE
        return _ok(result)
    except Exception as exc:
        return _fail(f"No se pudieron leer las competencias: {exc}")


def prerequisites(id: str) -> dict:
    """Prerrequisitos directos y transitivos de una habilidad."""
    try:
        skills = load_skills()
        if id not in skills:
            return _fail(f"Habilidad inexistente: {id!r}")
        graph = skill_graph(skills)
        direct = sorted(graph.predecessors(id))
        indirect = sorted(nx.ancestors(graph, id) - set(direct))
        return _ok({"directos": direct, "transitivos": indirect})
    except Exception as exc:
        return _fail(f"No se pudo consultar el grafo: {exc}")


def validate_route(ids: list[str]) -> dict:
    """Valida ids existentes, sin duplicados y en orden respecto a sus prerrequisitos."""
    try:
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            return _fail("ids debe ser una lista de textos")
        errors = topological_violations(ids, load_skills())
        errors += [f"id duplicado: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
        return _ok("ruta válida") if not errors else _fail("; ".join(errors))
    except Exception as exc:
        return _fail(f"No se pudo validar la ruta: {exc}")


# --- Esquemas de argumentos y registro ---
class SearchSkillsArgs(BaseModel):
    consulta: str = Field(description="palabras clave, por ejemplo 'álgebra y ecuaciones'")
    k: int = Field(default=config.RETRIEVAL_K, description="número de resultados (opcional)")
    tipo: str | None = Field(default=None, description="'académica' o 'blanda' (opcional)")


class CareerCompetenciesArgs(BaseModel):
    clave: str = Field(description="clave de carrera, por ejemplo 'ITC'")


class PrerequisitesArgs(BaseModel):
    id: str = Field(description="id de habilidad, por ejemplo 'MAT-02'")


class ValidateRouteArgs(BaseModel):
    ids: list[str] = Field(description="ids de habilidades en el orden propuesto")


TOOLS: dict[str, tuple[Callable[..., dict], str, type[BaseModel]]] = {
    "search_skills": (search_skills,
                      "Busca por significado entre las habilidades de la lista corta y devuelve id, nombre, descripción y score. "
                      "Úsala para leer la descripción de las que mejor sirven a un aspecto de tu primera carrera.",
                      SearchSkillsArgs),
    "career_competencies": (career_competencies,
                            "Da las competencias del Tec de una carrera (propias si es piloto, más las transversales), con nombre y descripción.",
                            CareerCompetenciesArgs),
    "prerequisites": (prerequisites,
                      "Da los prerrequisitos directos y transitivos de una habilidad.",
                      PrerequisitesArgs),
    "validate_route": (validate_route,
                       "Valida una lista ordenada de ids: existen, no se repiten y respetan el orden de prerrequisitos. "
                       "Es OBLIGATORIO llamarla antes de la respuesta final.",
                       ValidateRouteArgs),
}


def describe_tools() -> str:
    """Texto de las herramientas para el prompt del sistema."""
    lines = []
    for name, (_, description, args_schema) in TOOLS.items():
        params = ", ".join(f'"{n}": {f.description}' for n, f in args_schema.model_fields.items())
        lines.append(f"- {name}: {description} Argumentos: {{{params}}}")
    return "\n".join(lines)


def run_tool(name: str, arguments: dict, shortlist_ids: list[str] | None = None) -> dict:
    """Valida los argumentos y ejecuta la herramienta; cualquier error se vuelve observación.

    `shortlist_ids` restringe search_skills a la lista corta del alumno (el modelo no puede cambiarlo).
    """
    try:
        function, _, args_schema = TOOLS[name]
        args = args_schema.model_validate(arguments).model_dump()
        if name == "search_skills" and shortlist_ids is not None:
            args["ids"] = shortlist_ids
        return function(**args)
    except ValidationError as exc:
        return _fail(f"Argumentos inválidos para {name}: {exc.errors()[0]['loc']} {exc.errors()[0]['msg']}")
    except Exception as exc:
        return _fail(f"{type(exc).__name__}: {exc}")
