#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Bitácora de auditoría: una línea JSON por ruta o sugerencia, sin el perfil en claro."""

import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from core import skill_index

log = logging.getLogger(__name__)


def _append(record: dict) -> None:
    """Agrega una línea a la bitácora; un fallo al escribir nunca rompe al agente."""
    try:
        path = Path(config.AUDIT_LOG_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "catalog_hash": skill_index.catalog_hash(), "model": config.OLLAMA_MODEL, **record}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        log.exception("No se pudo escribir en la bitácora de auditoría")


def profile_hash(request) -> str:
    """sha256 (recortado) del perfil y las carreras; no se guarda el perfil en claro."""
    payload = {"perfil": request.perfil.model_dump(), "carreras": [c.model_dump() for c in request.carreras]}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:config.AUDIT_HASH_CHARS]


def log_route(request, outcome) -> None:
    """Registra una ruta: validez, fallback, costo, correcciones del arnés, guardrails e ids."""
    try:
        fixes = {t: sum(s.get("type") == t for s in outcome.trace) for t in config.HARNESS_FIX_TYPES}
        _append({"kind": "route", "profile_hash": profile_hash(request), "ok": outcome.ok, "fallback": outcome.fallback,
                 "latency_s": round(outcome.latency_s, 2), "tokens_in": outcome.tokens_in, "tokens_out": outcome.tokens_out,
                 "json_retries": outcome.json_retries, "harness_fixes": fixes,
                 "guardrail_hits": len(outcome.guardrails),
                 "route_ids": [h.id for h in outcome.ruta.habilidades] if outcome.ruta else []})
    except Exception:
        log.exception("No se pudo armar el registro de auditoría de la ruta")


def log_actions(skill_id: str, carreras: list[str], suggestions, info: dict) -> None:
    """Registra una sugerencia de acciones (sin texto generado)."""
    _append({"kind": "actions", "skill_id": skill_id, "careers": carreras, "ok": suggestions is not None,
             "fallback": False, "latency_s": round(info.get("latency_s", 0.0), 2), "tokens_in": info.get("tokens_in", 0),
             "tokens_out": info.get("tokens_out", 0), "guardrail_hits": len(info.get("guardrails", [])),
             "error": bool(info.get("error"))})
