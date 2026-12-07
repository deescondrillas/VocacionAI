#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Valida todos los archivos de data/. Sale con código 1 si hay algún error.

Adaptado de `validate_corpus` (A01739410_Embeddings.ipynb): conteo mínimo, palabras por
documento, ids duplicados, y se amplía al grafo de prerrequisitos y a los demás archivos.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

from config import (
    CAREERS_FILE, CAREERS_RIASEC_FILE, CIP_PATTERN, INTEREST_SCALE, INTEREST_TEST_FILE,
    ITEMS_PER_AREA, MAX_DIRECT_PREREQS, N_COMPETENCIES, N_INTEREST_ITEMS, N_SUBCOMPETENCIES,
    PILOT_CAREERS, PILOT_MIN_SKILLS, RIASEC, RIASEC_MAX, RIASEC_MIN, SKILL_DESC_MAX_WORDS,
    SKILL_DESC_MIN_WORDS, SKILL_FIELDS, SKILL_ID_PATTERN, SKILL_LEVELS, SKILL_TYPES, SKILLS_FILE,
    SKILLS_MAX, SKILLS_MIN, SOFT_SKILL_COMPETENCY_PREFIX, TEC_COMPETENCIES_FILE,
)
from agent.guardrails import check_injection
from core.catalog import skill_graph


def check_interest_test(test: dict) -> list[str]:
    """Valida el test: 30 reactivos, 5 por área, ids únicos y escala 1-5."""
    errors = []
    items = test.get("reactivos", [])
    if len(items) != N_INTEREST_ITEMS:
        errors.append(f"se esperaban {N_INTEREST_ITEMS} reactivos y hay {len(items)}")
    dup = [i for i, c in Counter(x.get("id") for x in items).items() if c > 1]
    if dup:
        errors.append(f"ids duplicados: {dup}")
    per_area = Counter(x.get("area") for x in items)
    for area in RIASEC:
        if per_area.get(area, 0) != ITEMS_PER_AREA:
            errors.append(f"área {area}: {per_area.get(area, 0)} reactivos (se esperaban {ITEMS_PER_AREA})")
    extra = set(per_area) - set(RIASEC)
    if extra:
        errors.append(f"áreas desconocidas: {sorted(map(str, extra))}")
    empty = [x.get("id") for x in items if not str(x.get("texto_es", "")).strip()]
    if empty:
        errors.append(f"reactivos sin texto: {empty}")
    if tuple(test.get("escala", {}).get("valores", ())) != INTEREST_SCALE:
        errors.append(f"escala distinta de {INTEREST_SCALE}")
    return errors


def check_careers(careers: list[dict], riasec: list[dict]) -> tuple[list[str], list[str]]:
    """Valida carreras y vectores RIASEC. Devuelve (errores, avisos)."""
    errors, warnings = [], []
    keys = [c["clave"] for c in careers]
    dup = [k for k, n in Counter(keys).items() if n > 1]
    if dup:
        errors.append(f"claves duplicadas: {dup}")
    missing_pilots = [p for p in PILOT_CAREERS if p not in keys]
    if missing_pilots:
        errors.append(f"carreras piloto ausentes: {missing_pilots}")
    bad_cip = [c["clave"] for c in careers if not re.match(CIP_PATTERN, c.get("cip", ""))]
    if bad_cip:
        errors.append(f"CIP con formato inválido: {bad_cip}")
    rkeys = [r["clave"] for r in riasec]
    dup_r = [k for k, n in Counter(rkeys).items() if n > 1]
    if dup_r:
        errors.append(f"claves duplicadas en careers_riasec: {dup_r}")
    unknown = sorted(set(rkeys) - set(keys))
    if unknown:
        errors.append(f"careers_riasec con claves fuera de careers: {unknown}")
    out_of_range = []
    for r in riasec:
        for area in RIASEC:
            try:
                ok = RIASEC_MIN <= float(r[area]) <= RIASEC_MAX
            except (KeyError, ValueError):
                ok = False
            if not ok:
                out_of_range.append(f"{r['clave']}.{area}")
    if out_of_range:
        errors.append(f"valores RIASEC fuera de [{RIASEC_MIN}, {RIASEC_MAX}]: {out_of_range}")
    without = sorted(set(keys) - set(rkeys))
    if without:
        warnings.append(f"carreras sin RIASEC: {without}")
    return errors, warnings


def check_competencies(comp: dict) -> list[str]:
    """Valida competencias transversales (7, 20 subcompetencias) y disciplinares de las pilotos."""
    errors = []
    trans = comp.get("transversales", [])
    if len(trans) != N_COMPETENCIES:
        errors.append(f"se esperaban {N_COMPETENCIES} competencias y hay {len(trans)}")
    subs = [s for c in trans for s in c.get("subcompetencias", [])]
    if len(subs) != N_SUBCOMPETENCIES:
        errors.append(f"se esperaban {N_SUBCOMPETENCIES} subcompetencias y hay {len(subs)}")
    codes = [c.get("codigo") for c in trans] + [s.get("codigo") for s in subs]
    dup = [k for k, n in Counter(codes).items() if n > 1]
    if dup:
        errors.append(f"códigos duplicados: {dup}")
    disc = comp.get("disciplinares", {})
    for pilot in PILOT_CAREERS:
        if not disc.get(pilot):
            errors.append(f"disciplinares vacías para {pilot}")
    with open(CAREERS_FILE, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if not disc.get(row["clave"]):
                errors.append(f"disciplinares vacías para la carrera {row['clave']}")
    return errors


def tec_codes(comp: dict) -> set[str]:
    """Todos los códigos de competencias (transversales, subcompetencias y disciplinares)."""
    codes = set()
    for c in comp.get("transversales", []):
        codes.add(c["codigo"])
        codes.update(s["codigo"] for s in c.get("subcompetencias", []))
    for lst in comp.get("disciplinares", {}).values():
        codes.update(x["codigo"] for x in lst)
    return codes


def check_skills(skills_list: list[dict], valid_codes: set[str]) -> list[str]:
    """Valida el catálogo de habilidades. `skills_list` es la lista de nodos del JSON."""
    errors = []
    n = len(skills_list)
    if not SKILLS_MIN <= n <= SKILLS_MAX:
        errors.append(f"{n} nodos fuera de [{SKILLS_MIN}, {SKILLS_MAX}]")

    well_formed = []
    for node in skills_list:
        nid = node.get("id", "?")
        for field, typ in SKILL_FIELDS.items():
            if field not in node:
                errors.append(f"{nid}: falta el campo '{field}'")
            elif not isinstance(node[field], typ) or isinstance(node[field], bool):
                errors.append(f"{nid}: '{field}' debe ser {typ.__name__}")
        well_formed.append(node)

    ids = [x.get("id") for x in well_formed]
    dup = [k for k, c in Counter(ids).items() if c > 1]
    if dup:
        errors.append(f"ids duplicados: {dup}")
    bad_id = [i for i in ids if not isinstance(i, str) or not re.match(SKILL_ID_PATTERN, i)]
    if bad_id:
        errors.append(f"ids con formato inválido: {bad_id}")

    skills = {x["id"]: x for x in well_formed if isinstance(x.get("id"), str)}
    for sid, x in skills.items():
        if x.get("tipo") not in SKILL_TYPES:
            errors.append(f"{sid}: tipo inválido {x.get('tipo')!r}")
        if x.get("nivel") not in SKILL_LEVELS:
            errors.append(f"{sid}: nivel inválido {x.get('nivel')!r}")
        if isinstance(x.get("descripcion"), str):
            words = len(x["descripcion"].split())
            if not SKILL_DESC_MIN_WORDS <= words <= SKILL_DESC_MAX_WORDS:
                errors.append(f"{sid}: descripción de {words} palabras fuera de [{SKILL_DESC_MIN_WORDS}, {SKILL_DESC_MAX_WORDS}]")
        for field in ("nombre", "descripcion"):  # texto del catálogo que el agente lee como observación
            if isinstance(x.get(field), str) and check_injection(x[field]):
                errors.append(f"{sid}: '{field}' parece una inyección de prompt {check_injection(x[field])}")
        if isinstance(x.get("fuente"), str) and not x["fuente"].strip():
            errors.append(f"{sid}: fuente vacía")

        pres = x.get("prerrequisitos") if isinstance(x.get("prerrequisitos"), list) else []
        if len(pres) > MAX_DIRECT_PREREQS:
            errors.append(f"{sid}: {len(pres)} prerrequisitos directos (máximo {MAX_DIRECT_PREREQS})")
        for pre in pres:
            if pre == sid:
                errors.append(f"{sid}: es prerrequisito de sí mismo")
            elif pre not in skills:
                errors.append(f"{sid}: prerrequisito inexistente {pre}")
            elif isinstance(x.get("nivel"), int) and isinstance(skills[pre].get("nivel"), int) \
                    and skills[pre]["nivel"] > x["nivel"]:
                errors.append(f"{sid}: prerrequisito {pre} de nivel mayor ({skills[pre]['nivel']} > {x['nivel']})")

        codes = x.get("competencias_tec") if isinstance(x.get("competencias_tec"), list) else []
        unknown = [c for c in codes if c not in valid_codes]
        if unknown:
            errors.append(f"{sid}: competencias_tec inexistentes {unknown}")
        if x.get("tipo") == "blanda" and not any(str(c).startswith(SOFT_SKILL_COMPETENCY_PREFIX) for c in codes):
            errors.append(f"{sid}: habilidad blanda sin código {SOFT_SKILL_COMPETENCY_PREFIX}")
        careers = x.get("carreras") if isinstance(x.get("carreras"), list) else []
        bad = [c for c in careers if c not in PILOT_CAREERS]
        if bad:
            errors.append(f"{sid}: carreras fuera de las piloto {bad}")

    for pilot in PILOT_CAREERS:
        count = sum(pilot in (x.get("carreras") or []) for x in skills.values())
        if count < PILOT_MIN_SKILLS:
            errors.append(f"{pilot}: {count} nodos (mínimo {PILOT_MIN_SKILLS})")

    cycles = list(nx.simple_cycles(skill_graph(skills)))
    if cycles:
        errors.append(f"ciclos en prerrequisitos: {cycles[:3]}")
    return errors


def _load_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _report(name: str, errors: list[str], warnings: list[str] = ()) -> bool:
    """Imprime el resultado de una verificación y devuelve True si pasó."""
    print(f"{'✔' if not errors else '✘'} {name}")
    for e in errors:
        print(f"    ✘ {e}")
    for w in warnings:
        print(f"    ⚠ {w}")
    return not errors


def main() -> int:
    ok = True
    ok &= _report("interest_test.json", check_interest_test(json.loads(INTEREST_TEST_FILE.read_text(encoding="utf-8"))))
    errs, warns = check_careers(_load_csv(CAREERS_FILE), _load_csv(CAREERS_RIASEC_FILE))
    ok &= _report("careers.csv y careers_riasec.csv", errs, warns)
    comp = json.loads(TEC_COMPETENCIES_FILE.read_text(encoding="utf-8"))
    ok &= _report("tec_competencies.json", check_competencies(comp))
    if SKILLS_FILE.exists():
        ok &= _report("skills.json", check_skills(_raw_nodes(), tec_codes(comp)))
    else:
        print("… skills.json: pendiente (el archivo aún no existe)")
    print("\nCatálogo válido." if ok else "\nHay errores en el catálogo.")
    return 0 if ok else 1


def _raw_nodes() -> list[dict]:
    """Lista de nodos tal como está en el JSON (conserva duplicados, que load_skills ocultaría)."""
    data = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
    return next(v for v in data.values() if isinstance(v, list)) if isinstance(data, dict) else data


if __name__ == "__main__":
    sys.exit(main())
