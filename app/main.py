#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Interfaz Streamlit de VocacionAI: bienvenida, test, carreras y ruta de habilidades."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import altair as alt
import pandas as pd
import streamlit as st
from streamlit_sortables import sort_items

import config
from agent.agent import build_route, suggest_actions
from agent.schemas import CareerChoice, RouteRequest
from app import texts
from core.catalog import load_skills
from core.interest_test import load_test, score
from core.recommender import all_careers, recommend
from core.skill_index import build_index, index_is_stale

st.set_page_config(page_title="VocacionAI", page_icon="🧭", layout="centered")

S = st.session_state
SATISFIED = ("en_progreso", config.MASTERED_STATE)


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


def _go(step: int) -> None:
    S.step = step


def _reset() -> None:
    S.clear()


def _stepper() -> None:
    left, right = st.columns([5, 1], vertical_alignment="center")
    with left:
        cols = st.columns(len(texts.STEPS))
        for i, (col, name) in enumerate(zip(cols, texts.STEPS)):
            mark = f"**{i + 1}. {name}**" if i == S.step else f"{i + 1}. {name}"
            col.markdown(mark if i <= S.step else f":gray[{mark}]")
        st.progress((S.step + 1) / len(texts.STEPS))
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
    st.iframe(texts.WELCOME_DIAGRAM, height=config.UI_DIAGRAM_HEIGHT)
    c1, c2 = st.columns(2)
    c1.button("Hacer test vocacional", type="primary", width="stretch", on_click=_go, args=(1,))
    c2.button("Comenzar con perfil ITC", width="stretch", on_click=_start_sample)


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
    if clave and all(c["clave"] != clave for c in S.choices):
        S.choices.append({"clave": clave})
    S.add_career = None


SORT_STYLE = """
.sortable-component.vertical {flex-direction: column; flex-wrap: nowrap;}
.sortable-component.vertical .sortable-container {padding: 0 !important; margin: 0 !important; width: 100%; background: transparent;}
.sortable-container-header {display: none;}
.sortable-container-body {background: transparent !important; padding: 0 !important;}
.sortable-item, .sortable-item:hover {background: #262730 !important; border: 1px solid #4A4B53; border-radius: 8px; color: #F2F2F2 !important;
    padding: 8px 12px !important; margin: 4px 0 !important; cursor: grab; box-sizing: border-box; position: relative; text-align: left;}
.sortable-item::after {content: "⠿"; color: #DBD1BD; position: absolute; right: 12px;}
.sortable-container + .sortable-container {margin-top: 8px !important;}
.sortable-container + .sortable-container .sortable-container-body {min-height: 44px; position: relative;
    border: 1px dashed #CC6D66; border-radius: 8px;}
.sortable-container + .sortable-container .sortable-container-body::before {content: "🗑  Arrastra aquí para quitar";
    color: #CC6D66; position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    font-size: 14px; pointer-events: none;}
"""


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
    chart = alt.Chart(df).mark_bar(color=config.UI_ACCENT).encode(
        x=alt.X("Área:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Puntaje:Q", title=None, scale=alt.Scale(domain=[0, config.ITEMS_PER_AREA * max(config.INTEREST_SCALE)])),
        tooltip=["Área", "Puntaje"]).properties(height=config.UI_PROFILE_CHART_HEIGHT)
    st.altair_chart(chart, width="stretch")
    code = S.profile.code()
    st.caption(f"Tu código: **{code}** · " + " · ".join(texts.RIASEC_NAMES[a] for a in code))
    if S.get("flat"):
        st.info("Tus respuestas salieron parejas; agrega con + las carreras que quieras explorar.")
    st.markdown("**Reordena la lista según tus preferidas**")
    claves = [c["clave"] for c in S.choices]
    labels = [f"{i + 1}. {names[k]}" for i, k in enumerate(claves)]
    boxes = sort_items([{"header": "Tu lista", "items": labels}, {"header": "Quitar", "items": []}],
                       multi_containers=True, direction="vertical", custom_style=SORT_STYLE, key="sort_" + "-".join(claves))
    to_clave = dict(zip(labels, claves))
    new_order = [to_clave[label] for label in boxes[0]["items"] if label in to_clave]
    if new_order != claves:  # se reordenó o se arrastró alguna al bote
        S.choices = [{"clave": k} for k in new_order]
        st.rerun()
    if len(S.choices) < config.ROUTE_CAREERS_MAX:
        taken = set(claves)
        with st.popover("+", width="stretch"):
            st.selectbox("Agregar una carrera", [k for k in names if k not in taken], format_func=names.get,
                         index=None, placeholder="Elige una carrera", key="add_career", on_change=_add)
    st.button("Generar mi ruta", type="primary", width="stretch", disabled=not S.choices, on_click=_go, args=(3,))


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
        memo[sid] = (chosen if chosen in SATISFIED else "disponible") if ok else "bloqueada"
        return memo[sid]

    return {sid: state(sid) for sid in route_ids}


def _set_state(sid: str) -> None:
    S.chosen[sid] = S[f"state_{sid}"]


def _generate() -> None:
    estados = {sid: v for sid, v in S.chosen.items() if v in SATISFIED}
    request = RouteRequest(perfil=S.profile, carreras=[CareerChoice(clave=c["clave"]) for c in S.choices], estados=estados)
    with st.status("Armando tu ruta...", expanded=True) as status:
        outcome = build_route(request, on_step=lambda ev: st.write(ev["mensaje"]))
        status.update(label="Ruta lista" if outcome.ruta else "No se pudo armar la ruta",
                      state="complete" if outcome.ruta else "error")
    S.outcome = outcome
    S.route_for = [c["clave"] for c in S.choices]
    S.ideas = {}
    S.selected = None


def _ideas(sid: str, carreras: list[str]) -> None:
    with st.status("Pensando ideas...", expanded=True) as status:
        suggestions, info = suggest_actions(sid, carreras, on_step=lambda ev: st.write(ev["mensaje"]))
        status.update(label="Ideas listas" if suggestions else "No se pudieron generar ideas",
                      state="complete" if suggestions else "error")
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
    st.caption(texts.AI_LABEL)


def _layout(ids: list[str], skills: dict) -> dict[str, tuple[float, float]]:
    """Posición por nodo: x = profundidad de prerrequisitos dentro de la ruta; y centrada por columna según prioridad."""
    in_route, memo = set(ids), {}

    def depth(sid: str) -> int:
        if sid not in memo:
            memo[sid] = 0  # corta ciclos
            memo[sid] = max((depth(p) + 1 for p in skills[sid].get("prerrequisitos", []) if p in in_route), default=0)
        return memo[sid]

    columns: dict[int, list[str]] = {}
    for sid in ids:  # ids ya vienen ordenados por prioridad
        columns.setdefault(depth(sid), []).append(sid)
    return {sid: (float(x), k - (len(col) - 1) / 2) for x, col in columns.items() for k, sid in enumerate(col)}


def _graph(ordered: list, states: dict[str, str], skills: dict) -> alt.Chart:
    ids = [h.id for h in ordered]
    pos = _layout(ids, skills)
    nodes = pd.DataFrame([{"id": h.id, "nombre": skills[h.id]["nombre"], "prioridad": h.prioridad, "x": pos[h.id][0],
                           "y": pos[h.id][1], "Estado": texts.STATE_LABELS[states[h.id]],
                           "grosor": config.UI_NODE_STROKE_SELECTED if h.id == S.get("selected") else config.UI_NODE_STROKE} for h in ordered])
    edges = pd.DataFrame([{"x": pos[p][0], "y": pos[p][1], "x2": pos[sid][0], "y2": pos[sid][1]}
                          for sid in ids for p in skills[sid].get("prerrequisitos", []) if p in pos],
                         columns=["x", "y", "x2", "y2"])
    xs, ys = nodes["x"], nodes["y"]
    x_scale = alt.Scale(domain=[xs.min() - config.UI_GRAPH_PADDING, xs.max() + config.UI_GRAPH_PADDING])
    y_scale = alt.Scale(domain=[ys.min() - config.UI_GRAPH_PADDING, ys.max() + config.UI_GRAPH_PADDING], reverse=True)
    x_enc, y_enc = alt.X("x:Q", axis=None, scale=x_scale), alt.Y("y:Q", axis=None, scale=y_scale)
    sel = alt.selection_point(name="nodo", fields=["id"], on="click")
    sel_text = alt.selection_point(name="nodo_txt", fields=["id"], on="click")  # el número tapa el círculo
    color = alt.Color("Estado:N", scale=alt.Scale(domain=[texts.STATE_LABELS[k] for k in config.UI_STATE_COLORS],
                                                   range=list(config.UI_STATE_COLORS.values())),
                      legend=alt.Legend(orient="bottom", direction="horizontal", title=None, labelFontSize=11))
    lines = alt.Chart(edges).mark_rule(color=config.UI_ACCENT, strokeWidth=1.5, opacity=0.6).encode(
        x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
    circles = alt.Chart(nodes).mark_circle(size=config.UI_NODE_SIZE, fill=config.UI_BG, opacity=1).encode(
        x=x_enc, y=y_enc, stroke=color, strokeWidth=alt.StrokeWidth("grosor:Q", legend=None, scale=None),
        tooltip=[alt.Tooltip("nombre:N", title="Habilidad")]).add_params(sel)
    labels = alt.Chart(nodes).mark_text(fontSize=14, fontWeight="bold", color=config.UI_TEXT).encode(
        x=x_enc, y=y_enc, text="prioridad:Q", tooltip=[alt.Tooltip("nombre:N", title="Habilidad")]).add_params(sel_text)
    height = max(config.UI_GRAPH_MIN_HEIGHT, config.UI_GRAPH_ROW_HEIGHT * int(nodes.groupby("x").size().max()))
    return (lines + circles + labels).properties(height=height).configure_view(strokeWidth=0)


def _route_step() -> None:
    names, skills = _careers(), _skills()
    st.title("Tu ruta de preparación")
    st.caption("Carreras: " + ", ".join(names[c["clave"]] for c in S.choices))
    if S.outcome is None or S.get("route_for") != [c["clave"] for c in S.choices]:
        try:
            _generate()
        except Exception:
            st.error(texts.FRIENDLY_ERROR)
            st.button("Volver a mis carreras", on_click=_go, args=(2,))
            return
    outcome = S.outcome
    if not outcome.ruta:
        st.error("No pudimos armar una ruta esta vez. Intenta de nuevo en un momento.")
        st.button("Volver a mis carreras", on_click=_go, args=(2,))
        return
    if getattr(outcome, "fallback", False):
        st.caption(texts.FALLBACK_INFO)
    ordered = sorted(outcome.ruta.habilidades, key=lambda h: h.prioridad)
    by_id = {h.id: h for h in ordered}
    states = _effective_states(list(by_id))
    if S.get("selected") not in by_id:
        S.selected = None
    graph_col, panel_col = st.columns([3, 2])
    with graph_col:
        event = st.altair_chart(_graph(ordered, states, skills), on_select="rerun", selection_mode=["nodo", "nodo_txt"],
                                key="route_graph", width="stretch")
    clicked = (event.selection.get("nodo") or event.selection.get("nodo_txt")) if event and event.selection else None
    if clicked and clicked[0].get("id") in by_id and clicked[0]["id"] != S.get("selected"):
        S.selected = clicked[0]["id"]
        st.rerun()
    with panel_col, st.container(border=True):
        sid = S.get("selected")
        if sid is None:
            st.caption("Haz clic en un nodo para ver la habilidad.")
        else:
            h, state = by_id[sid], states[sid]
            st.subheader(f"{h.prioridad}. {skills[sid]['nombre']}")
            if state == "bloqueada":
                st.markdown("**Bloqueada** · completa antes sus prerrequisitos")
            else:
                options = ["disponible", *SATISFIED]
                st.selectbox("Mi estado", options, index=options.index(state), format_func=texts.STATE_LABELS.get,
                             key=f"state_{sid}", on_change=_set_state, args=(sid,))
            if st.button("Dame ideas", key=f"idea_{sid}"):
                try:
                    _ideas(sid, h.carreras)
                except Exception:
                    st.error(texts.FRIENDLY_ERROR)
            if sid in S.ideas:
                _render_ideas(sid)
    regenerate, back = st.columns(2)
    if regenerate.button("Regenerar con mis estados actuales", type="primary", width="stretch"):
        try:
            _generate()
            st.rerun()
        except Exception:
            st.error(texts.FRIENDLY_ERROR)
    back.button("Volver a mis carreras", width="stretch", on_click=_go, args=(2,))
    with st.expander("Cómo se armó esta ruta"):
        rows = [{"paso": e.get("type"), "herramienta": e.get("tool") or "", "argumentos": str(e.get("args") or ""),
                 "resultado": str(e.get("result") or ""), "latencia_s": round(e.get("latency_s") or 0, 2)}
                for e in outcome.trace]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


_ensure_index()
_init()
_stepper()
{0: _welcome, 1: _test_step, 2: _careers_step, 3: _route_step}[S.step]()
