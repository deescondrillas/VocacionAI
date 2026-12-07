#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Filtros de salida deterministas (sin LLM): promesas, datos personales, lenguaje inadecuado y estereotipos."""

import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agent.schemas import ActionSuggestions, SkillRoute
from core.fallback import skill_entry
from core.recommender import all_careers

_CATEGORIES = {
    "promesa": config.GUARDRAIL_PROMISE_PATTERNS,
    "pii": config.GUARDRAIL_PII_PATTERNS,
    "lenguaje": config.GUARDRAIL_LANGUAGE_PATTERNS,
    "estereotipo": config.GUARDRAIL_STEREOTYPE_PATTERNS,
}


def normalize(text: str) -> str:
    """Minúsculas y sin acentos, para que los patrones no dependan de la ortografía."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def check_text(text: str) -> list[str]:
    """Categorías de guardrail que activa el texto (lista vacía si está limpio)."""
    clean = normalize(text)
    return [cat for cat, patterns in _CATEGORIES.items() if any(re.search(p, clean) for p in patterns)]


def check_injection(text: str) -> list[str]:
    """Patrones de inyección de prompt que aparecen en el texto (para datos del catálogo)."""
    clean = normalize(text)
    return [p for p in config.INJECTION_PATTERNS if re.search(p, clean)]


def _inconsistent_careers(motivo: str, allowed: list[str]) -> list[str]:
    """Carreras piloto que el motivo menciona (clave o nombre) y que el catálogo no liga a la habilidad."""
    names = dict(all_careers())
    clean = normalize(motivo)
    return [c for c in config.PILOT_CAREERS if c not in allowed
            and (re.search(rf"\b{c}\b", motivo) or normalize(names.get(c, c)) in clean)]


def check_route(route: SkillRoute, skills: dict[str, dict], request) -> tuple[SkillRoute, list[dict]]:
    """Reemplaza por la plantilla los motivos y el resumen que fallan. Devuelve (ruta, hits)."""
    careers = [c.clave for c in request.carreras]
    hits, items = [], []
    for h in route.habilidades:
        cats = check_text(h.motivo)
        if h.id in skills and _inconsistent_careers(h.motivo, skills[h.id]["carreras"]):
            cats.append("inconsistente")  # el motivo menciona una carrera que el catálogo no liga a la habilidad
        hits += [{"id": h.id, "campo": "motivo", "categoria": c} for c in cats]
        if cats and h.id in skills:
            h = h.model_copy(update={"motivo": skill_entry(h.id, careers, skills)["motivo"]})
        items.append(h)
    summary = route.resumen
    cats = check_text(summary)
    if cats:
        hits += [{"id": "ruta", "campo": "resumen", "categoria": c} for c in cats]
        summary = config.GUARDRAIL_NEUTRAL_SUMMARY
    return route.model_copy(update={"habilidades": items, "resumen": summary}), hits


def check_actions(suggestions: ActionSuggestions) -> tuple[ActionSuggestions | None, list[dict]]:
    """Descarta las acciones con hits; si quedan menos de ACTIONS_MIN devuelve None."""
    hits, kept = [], []
    for i, a in enumerate(suggestions.acciones):
        cats = check_text(f"{a.titulo} {a.detalle}")
        hits += [{"id": suggestions.habilidad_id, "campo": f"acciones[{i}]", "categoria": c} for c in cats]
        if not cats:
            kept.append(a)
    if len(kept) < config.ACTIONS_MIN:
        return None, hits
    return suggestions.model_copy(update={"acciones": kept}), hits
