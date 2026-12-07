#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Esquemas Pydantic que cruzan la frontera con el LLM: entradas cerradas y salidas acotadas."""

import sys
from pathlib import Path
from typing import Annotated, Literal, Union

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pydantic import BaseModel, Field, RootModel, create_model, field_validator, model_validator

import config
from core.catalog import load_skills
from core.interest_test import RiasecProfile
from core.recommender import all_careers
from core.shortlist import build_shortlist

ToolName = Literal[config.TOOL_NAMES]  # type: ignore[valid-type]
SkillState = Literal[config.SKILL_STATES]  # type: ignore[valid-type]
ReorderReason = Literal[config.REORDER_REASONS]  # type: ignore[valid-type]


# --- Salidas del agente ---
class PrioritizedSkill(BaseModel):
    id: str
    prioridad: int = Field(ge=1)
    motivo: str = Field(max_length=config.REASON_MAX_CHARS)
    carreras: list[str]


class SkillRoute(BaseModel):
    habilidades: list[PrioritizedSkill] = Field(min_length=config.ROUTE_MIN_SKILLS,
                                                max_length=config.ROUTE_MAX_SKILLS)
    resumen: str = Field(max_length=config.SUMMARY_MAX_CHARS)


class ToolCall(BaseModel):
    accion: Literal["herramienta"]
    herramienta: ToolName
    argumentos: dict


class FinalAnswer(BaseModel):
    accion: Literal["respuesta_final"]
    ruta: SkillRoute


class Action(BaseModel):
    tipo: Literal["habito", "milestone"]
    titulo: str
    detalle: str


class ActionSuggestions(BaseModel):
    habilidad_id: str
    acciones: list[Action] = Field(min_length=config.ACTIONS_MIN, max_length=config.ACTIONS_MAX)


# --- Entradas: solo datos cerrados, sin texto libre ---
class CareerChoice(BaseModel):
    clave: str
    motivo: ReorderReason | None = None


class RouteRequest(BaseModel):
    perfil: RiasecProfile
    carreras: list[CareerChoice] = Field(min_length=config.ROUTE_CAREERS_MIN, max_length=config.ROUTE_CAREERS_MAX)
    estados: dict[str, SkillState] = {}

    @field_validator("carreras")
    @classmethod
    def _known_careers(cls, value: list[CareerChoice]) -> list[CareerChoice]:
        valid = {clave for clave, _ in all_careers()}
        claves = [c.clave for c in value]
        unknown = [c for c in claves if c not in valid]
        if unknown:
            raise ValueError(f"Carreras inexistentes: {', '.join(unknown)}")
        if len(set(claves)) != len(claves):
            raise ValueError("Hay carreras repetidas")
        return value

    @model_validator(mode="after")
    def _known_skills(self) -> "RouteRequest":
        unknown = sorted(set(self.estados) - set(load_skills()))
        if unknown:
            raise ValueError(f"Habilidades inexistentes en estados: {', '.join(unknown)}")
        return self


def route_schema_for(request: RouteRequest, shortlist_ids: list[str] | None = None) -> type[BaseModel]:
    """AgentStep específico de la solicitud: ids y carreras restringidos con enum (decodificación restringida).

    Los ids son los de la lista corta (core/shortlist.py) sin las habilidades dominadas; las carreras, las de la solicitud.
    Las clases estáticas siguen siendo la referencia de validación y tipado.
    """
    if shortlist_ids is None:
        shortlist_ids = [r["id"] for r in build_shortlist([c.clave for c in request.carreras], request.estados)]
    ids = tuple(sid for sid in shortlist_ids if request.estados.get(sid) != config.MASTERED_STATE)
    claves = tuple(c.clave for c in request.carreras)
    skill = create_model("PrioritizedSkillFor", __base__=PrioritizedSkill,
                         id=(Literal[ids], ...), carreras=(list[Literal[claves]], ...))  # type: ignore[valid-type]
    route = create_model("SkillRouteFor", __base__=SkillRoute,
                         habilidades=(list[skill], Field(min_length=config.ROUTE_MIN_SKILLS,
                                                         max_length=config.ROUTE_MAX_SKILLS)))
    final = create_model("FinalAnswerFor", __base__=FinalAnswer, ruta=(route, ...))
    return create_model("AgentStepFor",
                        __base__=RootModel[Annotated[Union[ToolCall, final], Field(discriminator="accion")]])
