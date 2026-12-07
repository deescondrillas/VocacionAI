#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Interfaz Streamlit de VocacionAI: bienvenida, test, carreras y ruta de habilidades."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import altair as alt
import pandas as pd
import streamlit as st

import config
from agent.agent import build_route, suggest_actions
from agent.schemas import CareerChoice, RouteRequest
from app.graph import route_graph
from core.catalog import load_skills
from core.recommender import all_careers, load_test, recommend, score
from core.skill_index import build_index, index_is_stale

st.set_page_config(page_title="VocacionAI", page_icon="🧭", layout="centered")

S = st.session_state
SATISFIED = ("en_progreso", config.MASTERED_STATE)

# --- Textos de la interfaz ---
STEPS = ("Inicio", "Test", "Carreras", "Ruta")
WELCOME_DIAGRAM = '''
<style>
html,body{margin:0;padding:0;background:transparent;}
svg{display:block;width:100%;height:auto;}
.t{width:100%;height:100%;display:flex;align-items:center;justify-content:center;text-align:center;box-sizing:border-box;padding:8px 12px;color:#F2F2F2;font:14px/1.3 "Source Sans Pro","Source Sans 3",sans-serif;}
</style>
<svg viewBox="30 30 740 240" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Flujo: test o perfil muestra, lista de carreras sugeridas, ruta de preparación">
  <g fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="40" y="40" width="186" height="100" rx="10" stroke="#F2F2F2"/>
    <rect x="40" y="160" width="186" height="100" rx="10" stroke="#CC6D66"/>
    <rect x="307" y="40" width="186" height="220" rx="10" stroke="#F2F2F2"/>
    <rect x="574" y="40" width="186" height="220" rx="10" stroke="#F2F2F2"/>
    <path d="M226 210 H256 Q266 210 266 200 V160 Q266 150 276 150 H295" stroke="#CC6D66"/>
    <path d="M226 90 H256 Q266 90 266 100 V140 Q266 150 276 150 H295" stroke="#F2F2F2"/>
    <path d="M493 150 H562" stroke="#F2F2F2"/>
    <path d="M307 150 L295 143 V157 Z" stroke="#F2F2F2" fill="#F2F2F2"/>
    <path d="M574 150 L562 143 V157 Z" stroke="#F2F2F2" fill="#F2F2F2"/>
  </g>
  <foreignObject x="40" y="40" width="186" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Hacer test vocacional (30 preguntas)</div></foreignObject>
  <foreignObject x="40" y="160" width="186" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Empezar con un perfil muestra</div></foreignObject>
  <foreignObject x="307" y="40" width="186" height="220"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Lista de carreras sugeridas según los resultados</div></foreignObject>
  <foreignObject x="574" y="40" width="186" height="220"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Creación de una ruta de preparación para explorar esas carreras</div></foreignObject>
</svg>
'''
RIASEC_NAMES = {"R": "Realista", "I": "Investigador", "A": "Artístico", "S": "Social", "E": "Emprendedor", "C": "Convencional"}
AI_LABEL = "Sugerencia de IA"
FALLBACK_INFO = "Ruta generada por reglas (el modelo no respondió)"
FRIENDLY_ERROR = "Algo salió mal y no pudimos completar la acción. Intenta de nuevo; si sigue fallando, usa el botón Reiniciar arriba a la derecha."


# --- Datos en caché ---
@st.cache_data
def _test() -> dict:
    return load_test()


@st.cache_data
def _skills() -> dict:
    return load_skills()


@st.cache_data
def _careers() -> dict[str, str]:
    return dict(all_careers())


@st.cache_resource(show_spinner="Preparando el índice de habilidades (la primera vez tarda unos minutos)…")
def _ensure_index() -> None:
    if index_is_stale():
        build_index()


def _init() -> None:
    S.setdefault("step", 0)
    S.setdefault("page", 0)
    S.setdefault("answers", {})
    S.setdefault("choices", None)  # lista de {"clave"}
    S.setdefault("chosen", {})  # estado autorreportado por habilidad
    S.setdefault("outcome", None)
    S.setdefault("ideas", {})
    S.setdefault("selected", None)
    S.setdefault("notes", {})  # notas libres por habilidad; nunca se envían al LLM


def _go(step: int) -> None:
    S.step = step


def _new_route() -> None:
    S.outcome = None  # obliga a generar de nuevo con las carreras y estados vigentes
    _go(3)


def _back_button() -> None:
    st.button("Volver a selección de carreras", type="primary", width="stretch", on_click=_go, args=(2,))


def _reset() -> None:
    S.clear()


def _stepper() -> None:
    """Un segmento bajo cada etapa: pasadas atenuadas, actual sólida, siguientes vacías; en la última, todo lleno."""
    left, right = st.columns([5, 1], vertical_alignment="center")
    with left:
        cols = st.columns(len(STEPS))  # columnas iguales: todos los segmentos miden lo mismo
        for i, (col, name) in enumerate(zip(cols, STEPS)):
            label = f"{i + 1}\\. {name}"  # punto escapado: si no, Markdown lo vuelve lista numerada
            mark = f"**{label}**" if i == S.step else label
            col.markdown(mark if i <= S.step else f":gray[{mark}]", text_alignment="center")
            fill = "var(--st-primary-color, #CC6D66)" if i <= S.step else "rgba(242,242,242,.15)"
            dim = ";opacity:.5" if i < S.step else ""
            col.html(f'<div style="height:6px;border-radius:3px;background:{fill}{dim}"></div>')
    with right:
        st.button("Reiniciar", on_click=_reset, help="Borra tus respuestas y empieza de nuevo")


def _sample_answers() -> dict[str, int]:
    """Respuestas que reproducen config.UI_SAMPLE_SCORES: el puntaje de cada área se reparte lo más parejo posible."""
    by_area: dict[str, list[str]] = {}
    for it in _test()["reactivos"]:
        by_area.setdefault(it["area"], []).append(it["id"])
    answers = {}
    for area, ids in by_area.items():
        base, extra = divmod(config.UI_SAMPLE_SCORES[area], len(ids))
        for k, item_id in enumerate(ids):
            answers[item_id] = min(max(base + (k < extra), min(config.INTEREST_SCALE)), max(config.INTEREST_SCALE))
    return answers


def _start_sample() -> None:
    answers = _sample_answers()
    S.answers = answers
    for item_id, value in answers.items():
        S[f"q_{item_id}"] = value
    S.choices, S.outcome, S.chosen, S.ideas = None, None, {}, {}
    S.pin_first = config.UI_SAMPLE_CAREER
    _go(2)


# --- Pasos ---
def _welcome() -> None:
    st.title("VocacionAI")
    st.write("Una guía para explorar carreras y habilidades a desarrollar antes de entrar a la universidad")
    st.iframe(WELCOME_DIAGRAM, height=config.UI_DIAGRAM_HEIGHT)
    c1, c2 = st.columns(2)
    c1.button("Hacer test vocacional", width="stretch", on_click=_go, args=(1,))
    c2.button("Comenzar con perfil ITC", type="primary", width="stretch", on_click=_start_sample)


def _test_step() -> None:
    data = _test()
    items, scale = data["reactivos"], data["escala"]
    labels = dict(zip(scale["valores"], scale["etiquetas"]))
    n_pages = -(-len(items) // config.ITEMS_PER_PAGE)
    page = min(S.page, n_pages - 1)
    st.subheader(f"Test de intereses ({page + 1} de {n_pages})")
    st.caption("¿Qué tanto te gustaría hacer cada actividad?")
    chunk = items[page * config.ITEMS_PER_PAGE:(page + 1) * config.ITEMS_PER_PAGE]
    for it in chunk:
        value = st.radio(f"{it['id']}. {it['texto_es']}", scale["valores"], index=(scale["valores"].index(S.answers[it["id"]]) if it["id"] in S.answers else None),
                         format_func=labels.get, horizontal=True, key=f"q_{it['id']}")
        if value is not None:
            S.answers[it["id"]] = value
    done = all(it["id"] in S.answers for it in chunk)
    answered = sum(it["id"] in S.answers for it in items)
    st.caption(f"Respondidas: {answered} de {len(items)}")
    prev, nxt = st.columns(2)
    if page > 0:
        prev.button("Anterior", on_click=lambda: S.update(page=page - 1))
    last = page == n_pages - 1
    if nxt.button("Ver mis carreras" if last else "Siguiente", type="primary", disabled=not done):
        if last:
            S.step = 2
            S.choices = None
            S.pin_first = None
        else:
            S.page = page + 1
        st.rerun()
    st.caption(data["atribucion"])


def _add() -> None:
    clave = S.get("add_career")
    if clave in _careers() and all(c["clave"] != clave for c in S.choices):
        S.choices.append({"clave": clave})
    S.add_career = None


def _move(i: int, delta: int) -> None:
    j = i + delta
    S.choices[i], S.choices[j] = S.choices[j], S.choices[i]


def _remove(i: int) -> None:
    S.choices.pop(i)


def _career_list(names: dict[str, str]) -> None:
    """Una fila por carrera: nombre, subir, bajar y quitar."""
    st.html("<style>[class*='st-key-row_'] {padding: 4px 8px 4px 14px;}</style>")
    last = len(S.choices) - 1
    for i, c in enumerate(S.choices):
        with st.container(border=True, horizontal=True, vertical_alignment="center", gap="small", key=f"row_{c['clave']}"):
            st.markdown(f"{i + 1}. {names[c['clave']]}", width="stretch")
            st.button(":material/arrow_upward:", key=f"up_{c['clave']}", type="tertiary",
                      disabled=i == 0, on_click=_move, args=(i, -1))
            st.button(":material/arrow_downward:", key=f"down_{c['clave']}", type="tertiary",
                      disabled=i == last, on_click=_move, args=(i, 1))
            st.button(":red[:material/delete:]", key=f"del_{c['clave']}", type="tertiary",
                      on_click=_remove, args=(i,))


def _careers_step() -> None:
    S.profile = score(S.answers)
    if S.choices is None:
        rec = recommend(S.profile)
        S.choices = [{"clave": m.clave} for m in rec.careers][:config.UI_SEED_CAREERS]
        S.flat = rec.flat_profile
        pin = S.get("pin_first")
        if pin:
            rest = [c for c in S.choices if c["clave"] != pin]
            S.choices = [{"clave": pin}, *rest][:config.UI_SEED_CAREERS]
    names = _careers()
    st.title("Sugerencias según tu perfil")
    df = pd.DataFrame({"Área": list(config.RIASEC), "Puntaje": [getattr(S.profile, a) for a in config.RIASEC]})
    chart = alt.Chart(df).mark_bar(color=config.UI_ACCENT, cornerRadiusTopLeft=8, cornerRadiusTopRight=8).encode(
        x=alt.X("Área:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Puntaje:Q", title=None, scale=alt.Scale(domain=[0, config.ITEMS_PER_AREA * max(config.INTEREST_SCALE)])),
        tooltip=["Área", "Puntaje"]).properties(height=config.UI_PROFILE_CHART_HEIGHT)
    st.altair_chart(chart, width="stretch")
    code = S.profile.code()
    st.caption(f"Tu código: **{code}** · " + " · ".join(RIASEC_NAMES[a] for a in code))
    if S.get("flat"):
        st.info("Tus respuestas salieron parejas; agrega con + las carreras que quieras explorar.")
    st.markdown("**Reordena la lista según tus preferidas**")
    _career_list(names)
    if len(S.choices) < config.ROUTE_CAREERS_MAX:
        taken = {c["clave"] for c in S.choices}
        with st.popover("+", width="stretch"):
            st.selectbox("Agregar una carrera", [k for k in names if k not in taken], format_func=names.get,
                         index=None, placeholder="Elige una carrera", key="add_career", on_change=_add)
    st.button("Generar mi ruta", type="primary", width="stretch", disabled=not S.choices, on_click=_new_route)


# --- Ruta ---
def _effective_states(route_ids: list[str]) -> dict[str, str]:
    """Estado vigente por habilidad: bloqueada si algún prerrequisito no está en progreso/dominada."""
    skills, in_route, memo = _skills(), set(route_ids), {}

    def state(sid: str) -> str:
        if sid in memo:
            return memo[sid]
        memo[sid] = "bloqueada"  # corta ciclos
        ok = all(pre not in skills or (pre not in in_route and S.chosen.get(pre, "dominada") in SATISFIED)
                 or (pre in in_route and state(pre) in SATISFIED) for pre in skills[sid].get("prerrequisitos", []))
        chosen = S.chosen.get(sid)
        memo[sid] = (chosen if chosen in SATISFIED else "no_iniciada") if ok else "bloqueada"
        return memo[sid]

    return {sid: state(sid) for sid in route_ids}


def _set_state(sid: str) -> None:
    S.chosen[sid] = S[f"state_{sid}"]


def _generate() -> None:
    estados = {sid: v for sid, v in S.chosen.items() if v in SATISFIED}
    request = RouteRequest(perfil=S.profile, carreras=[CareerChoice(clave=c["clave"]) for c in S.choices], estados=estados)
    progress = st.empty()
    with progress.status("Armando tu ruta...", expanded=True) as status:
        outcome = build_route(request, on_step=lambda ev: st.write(ev["mensaje"]))
        if not outcome.ruta:
            status.update(label="No se pudo armar la ruta", state="error")
    if outcome.ruta:
        progress.empty()  # con la ruta lista, el avance ya no se muestra
    S.outcome = outcome
    S.ideas = {}
    S.selected = None


def _ideas(sid: str, carreras: list[str]) -> None:
    progress = st.empty()
    with progress.status("Pensando ideas...", expanded=True) as status:
        suggestions, info = suggest_actions(sid, carreras, on_step=lambda ev: st.write(ev["mensaje"]))
        if not suggestions:
            status.update(label="No se pudieron generar ideas", state="error")
    if suggestions:
        progress.empty()  # con las ideas listas, el avance ya no se muestra
    S.ideas[sid] = (suggestions, info)


def _render_ideas(sid: str) -> None:
    suggestions, _ = S.ideas[sid]
    if suggestions is None:
        st.warning("No se pudieron generar ideas ahora; intenta de nuevo.")
        return
    for kind, title in (("habito", "Hábitos"), ("milestone", "Metas (milestones)")):
        acts = [a for a in suggestions.acciones if a.tipo == kind]
        if acts:
            st.markdown(f"**{title}**")
            for a in acts:
                st.markdown(f"- **{a.titulo}:** {a.detalle}")
    st.caption(AI_LABEL)


def _set_note(sid: str) -> None:
    S.notes[sid] = S[f"note_{sid}"]


def _careers_menu(claves: list[str]) -> None:
    """Menú numerado: el botón muestra la primera carrera y al abrirlo aparecen las demás."""
    names = _careers()
    first, *rest = [f"{i}. {names[k]}" for i, k in enumerate(claves, 1)]
    if not rest:
        st.markdown(first)
        return
    with st.popover(first, width="stretch"):
        for name in rest:
            st.markdown(name)


def _skill_card(by_id: dict, states: dict[str, str], skills: dict) -> None:
    with st.container(border=True):
        sid = S.get("selected")
        if sid is None:
            st.caption("Haz clic en un nodo para ver la habilidad.")
            return
        h, state = by_id[sid], states[sid]
        st.markdown(f"#### {h.prioridad}. {skills[sid]['nombre']}")
        if state == "bloqueada":
            st.markdown("**Bloqueada** · completa antes sus prerrequisitos")
        else:
            options = ["no_iniciada", *SATISFIED]
            st.selectbox("Estado", options, index=options.index(state), format_func=config.UI_STATE_LABELS.get,
                         key=f"state_{sid}", on_change=_set_state, args=(sid,))
        st.html("""
<style>
div[data-testid="stTextArea"] textarea {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  overflow-x: hidden;
  word-break: break-word;
}
</style>
""")
        st.text_area("Notas", value=S.notes.get(sid, ""), key=f"note_{sid}", on_change=_set_note, args=(sid,),
                     placeholder="Qué vas a hacer para aprender esta habilidad", height=config.UI_NOTES_HEIGHT)
        if st.button("Dame ideas", key=f"idea_{sid}"):
            try:
                _ideas(sid, h.carreras)
            except Exception:
                st.error(FRIENDLY_ERROR)
        if sid in S.ideas:
            _render_ideas(sid)


def _route_step() -> None:
    skills = _skills()
    st.title("Tu ruta de preparación")
    _careers_menu([c["clave"] for c in S.choices])
    if S.outcome is None:
        try:
            _generate()
        except Exception:
            st.error(FRIENDLY_ERROR)
            _back_button()
            return
    outcome = S.outcome
    if not outcome.ruta:
        st.error("No pudimos armar una ruta esta vez. Intenta de nuevo en un momento.")
        _back_button()
        return
    if getattr(outcome, "fallback", False):
        st.caption(FALLBACK_INFO)
    ordered = sorted(outcome.ruta.habilidades, key=lambda h: h.prioridad)
    by_id = {h.id: h for h in ordered}
    states = _effective_states(list(by_id))
    if S.get("selected") not in by_id:
        S.selected = None
    clicked = route_graph(ordered, states, skills, S.get("selected"))
    if clicked in by_id and clicked != S.get("selected"):
        S.selected = clicked
        st.rerun()
    _skill_card(by_id, states, skills)
    _back_button()
    with st.expander("Cómo se armó esta ruta"):
        rows = [{"paso": e.get("type"), "herramienta": e.get("tool") or "", "argumentos": str(e.get("args") or ""),
                 "resultado": str(e.get("result") or ""), "latencia_s": round(e.get("latency_s") or 0, 2)}
                for e in outcome.trace]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


_ensure_index()
_init()
_stepper()
{0: _welcome, 1: _test_step, 2: _careers_step, 3: _route_step}[S.step]()
