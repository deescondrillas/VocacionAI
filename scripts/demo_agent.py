#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Verificación por consola del agente: rutas para perfiles sintéticos y acciones sugeridas."""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from agent.agent import build_route, suggest_actions
from agent.schemas import CareerChoice, RouteRequest
from agent.tools import validate_route
from core.interest_test import RiasecProfile

MOTIVE_CHARS = 80  # largo del motivo que se imprime


def profile(**high: int) -> RiasecProfile:
    return RiasecProfile(**{a: high.get(a, 8) for a in config.RIASEC})


CASES = [
    ("I/C -> ITC primero", profile(I=25, C=22, E=10, S=9), ["ITC", "IDS", "ITD"]),
    ("A -> LDI primero", profile(A=25), ["LDI", "LAD", "LC"]),
    ("E/S -> LED primero", profile(E=25, S=22), ["LED", "LRI", "LDE"]),
    ("Primera carrera sin ruta piloto", profile(I=25, C=22, E=10, S=9), ["IAG", "ITC"]),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo del agente de rutas")
    parser.add_argument("--model", default=config.OLLAMA_MODEL, help="modelo de Ollama (no cambia config.py)")
    parser.add_argument("--only", type=int, help="correr solo el caso N (1 a 4)")
    args = parser.parse_args()
    config.OLLAMA_MODEL = args.model  # solo en este proceso
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    print(f"MODELO: {args.model}")
    rows, sample, first_route = [], None, None
    cases = [CASES[args.only - 1]] if args.only else CASES
    for title, prof, claves in cases:
        print(f"\n{'=' * 90}\n{title}: código {prof.code()}, carreras {claves}")
        request = RouteRequest(perfil=prof, carreras=[CareerChoice(clave=c) for c in claves])
        outcome = build_route(request)
        calls = sum(1 for t in outcome.trace if t.get("origen") != "harness")
        print(f"ok={outcome.ok} fallback={outcome.fallback} latencia={outcome.latency_s:.1f}s llamadas={calls} "
              f"tokens in/out={outcome.tokens_in}/{outcome.tokens_out} reintentos_json={outcome.json_retries}")
        for t in outcome.trace:
            print(f"  paso {t['step']} [{t['type']}{'/' + t['origen'] if t.get('origen') else ''}] "
                  f"{t['tool'] or ''} {t['latency_s']}s :: {str(t['result'])[:100]}")
            if t['type'] == 'reordenado':
                print('     reordenado', t['antes'], '->', t['despues'])
        if outcome.error:
            print("  ERROR:", outcome.error)
        ids = [h.id for h in outcome.ruta.habilidades] if outcome.ruta else []
        if outcome.ruta:
            for h in outcome.ruta.habilidades:
                print(f"  {h.prioridad:>2}. {h.id} {','.join(h.carreras)} | {h.motivo[:MOTIVE_CHARS]}")
            print("  validate_route:", validate_route(ids))
            if sample is None:
                sample = (title, outcome.ruta)
            if first_route is None:
                first_route = (ids[0], claves)
        rows.append((title, outcome.ok, outcome.latency_s, calls, f"{outcome.tokens_in}/{outcome.tokens_out}",
                     outcome.json_retries, ids, outcome.fallback,
                     " ".join(f"{k}={sum(1 for t in outcome.trace if t['type'] == k)}"
                              for k in ("deduplicado", "reordenado", "desanclado", "completado", "cobertura")),
                     max((t["tokens_in"] + t["tokens_out"] for t in outcome.trace), default=0)))
    print(f"\n{'=' * 90}\nTABLA ({args.model})\n| caso | ok | fallback | latencia s | llamadas | tokens in/out | reintentos json | arreglos del arnés | máx tokens/llamada | ids |\n|---|---|---|---|---|---|---|---|---|---|")
    for title, ok, lat, calls, tok, rt, ids, fb, fixes, peak in rows:
        print(f"| {title} | {ok} | {fb} | {lat:.1f} | {calls} | {tok} | {rt} | {fixes} | {peak} | {' '.join(ids)} |")
    if sample:
        print(f"\nRUTA DE MUESTRA ({sample[0]}), motivos completos:")
        for h in sample[1].habilidades:
            print(f"  {h.prioridad}. {h.id} [{','.join(h.carreras)}] {h.motivo}")
        print("  resumen:", sample[1].resumen)
    if first_route:
        skill_id, claves = first_route
        print(f"\nsuggest_actions({skill_id}, {claves})")
        suggestions, info = suggest_actions(skill_id, claves)
        print(info)
        if suggestions:
            for a in suggestions.acciones:
                print(f"  [{a.tipo}] {a.titulo}: {a.detalle[:MOTIVE_CHARS]}")


if __name__ == "__main__":
    main()
