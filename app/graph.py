#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Grafo de la ruta: nodos que se pueden arrastrar en una simulación de fuerzas; devuelve el nodo tocado."""

import networkx as nx
import streamlit as st

import config

_JS = r"""
const SVG = "http://www.w3.org/2000/svg";
const POS = new Map();  // posición de cada habilidad entre reruns, para que el grafo no salte al seleccionar

function el(tag, attrs = {}, parent) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}

export default function ({ parentElement, data, setTriggerValue }) {
  parentElement.__stop?.();
  const box = parentElement.querySelector(".graph");
  const legend = parentElement.querySelector(".legend");
  const { R, H } = data.sizes;
  const C = data.colors;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hadFocus = parentElement.contains(document.activeElement);

  legend.innerHTML = data.legend.map(([label, color, filled]) =>
    `<span><i style="${filled ? `background:${color};` : ""}border-color:${color}"></i>${label}</span>`).join("");

  // --- Datos y siembra determinista ---
  let W = box.clientWidth || 600;
  const levels = Math.max(...data.nodes.map((n) => n.level)) + 1;
  const perLevel = {};
  const nodes = data.nodes.map((n) => {
    const i = (perLevel[n.level] = (perLevel[n.level] ?? -1) + 1);
    const saved = POS.get(n.id);
    const x = saved?.x ?? W / 2 + (i - 2) * 60 + (n.level % 2) * 30;
    const y = saved?.y ?? H * (n.level + 1) / (levels + 1);
    return { ...n, x, y, vx: 0, vy: 0, fx: null, fy: null, fresh: !saved };
  });
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const links = [
    ...data.weak.map(([a, b]) => ({ s: byId[a], t: byId[b], strong: false })),
    ...data.strong.map(([a, b]) => ({ s: byId[a], t: byId[b], strong: true })),
  ];
  const near = Object.fromEntries(nodes.map((n) => [n.id, new Set([n.id])]));
  links.filter((l) => l.strong).forEach((l) => { near[l.s.id].add(l.t.id); near[l.t.id].add(l.s.id); });

  // --- Dibujo ---
  box.innerHTML = "";
  const svg = el("svg", { height: H, role: "group", "aria-label": "Grafo de tu ruta" }, box);
  const defs = el("defs", {}, svg);
  const shadow = (id, dy, blur) => el("feDropShadow",
    { dx: 0, dy, stdDeviation: blur, "flood-color": "#000", "flood-opacity": 0.6 }, el("filter", { id, x: "-50%", y: "-50%", width: "200%", height: "200%" }, defs));
  shadow("rg-rest", 2, 2.5);
  shadow("rg-lift", 6, 5);
  el("path", { d: "M0,0 L8,4 L0,8 Z", fill: C.text },
     el("marker", { id: "rg-arrow", viewBox: "0 0 8 8", refX: 8, refY: 4, markerWidth: 6, markerHeight: 6,
                    markerUnits: "userSpaceOnUse", orient: "auto" }, defs));
  const edgeLayer = el("g", {}, svg);
  const nodeLayer = el("g", {}, svg);

  links.forEach((l) => {
    l.line = el("line", { class: `edge ${l.strong ? "strong" : "weak"}`, stroke: l.strong ? C.text : C.accent,
                          "stroke-width": l.strong ? data.sizes.strongW : data.sizes.weakW,
                          ...(l.strong ? { "marker-end": "url(#rg-arrow)" } : {}) }, edgeLayer);
  });

  const pick = (n) => setTriggerValue("node", n.id);
  nodes.forEach((n) => {
    const blocked = n.state === "bloqueada";
    const color = C.states[n.state];
    n.g = el("g", { class: "node", tabindex: 0, role: "button", "aria-label": n.name,
                    "aria-pressed": String(n.id === data.selected) }, nodeLayer);
    el("title", {}, n.g).textContent = n.name;
    n.lift = el("g", { class: "lift", filter: "url(#rg-rest)" }, n.g);
    const lift = n.lift;
    if (n.id === data.selected) el("circle", { class: "halo", r: R + 5, fill: "none", stroke: C.accent, "stroke-width": 2 }, lift);
    el("circle", { class: "body", r: blocked ? R - 1 : R, fill: blocked ? C.bg : color,
                   stroke: blocked ? color : "none", "stroke-width": 2 }, lift);
    el("text", { fill: blocked ? color : C.bg }, lift).textContent = n.n;
  });

  // --- Simulación de fuerzas ---
  const CHARGE = 300, GRAVITY = 0.05, DECAY = 0.42, GAP = R * 2 + 12;
  let alpha = nodes.some((n) => n.fresh) ? 1 : 0.04, target = 0, frame = null;

  function tick() {
    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        let dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy;
        if (d2 < 1) { dx = (j - i) * 0.5; dy = 0.5; d2 = dx * dx + dy * dy; }
        const f = CHARGE * alpha / d2;
        a.vx -= dx * f; a.vy -= dy * f; b.vx += dx * f; b.vy += dy * f;
      }
    }
    links.forEach(({ s, t, strong }) => {
      const dx = t.x - s.x, dy = t.y - s.y, d = Math.hypot(dx, dy) || 1;
      const k = (d - (strong ? data.sizes.strongDist : data.sizes.weakDist)) / d * alpha * (strong ? 0.7 : 0.15) / 2;
      s.vx += dx * k; s.vy += dy * k; t.vx -= dx * k; t.vy -= dy * k;
    });
    nodes.forEach((n) => {
      n.vx += (W / 2 - n.x) * GRAVITY * alpha;
      n.vy += (H / 2 - n.y) * GRAVITY * alpha;
      if (n.fx !== null) { n.x = n.fx; n.y = n.fy; n.vx = n.vy = 0; return; }
      n.vx *= 1 - DECAY; n.vy *= 1 - DECAY;
      n.x += n.vx; n.y += n.vy;
    });
    for (let i = 0; i < nodes.length; i++) {  // colisión: separa los nodos que se enciman
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
        if (d >= GAP) continue;
        const push = (GAP - d) / d / 2;
        if (a.fx === null) { a.x -= dx * push; a.y -= dy * push; }
        if (b.fx === null) { b.x += dx * push; b.y += dy * push; }
      }
    }
    const m = R + 8;
    nodes.forEach((n) => {
      n.x = Math.min(W - m, Math.max(m, n.x));
      n.y = Math.min(H - m, Math.max(m, n.y));
      POS.set(n.id, { x: n.x, y: n.y });
    });
    alpha += (target - alpha) * 0.0228;
  }

  function draw() {
    links.forEach(({ s, t, strong, line }) => {
      const dx = t.x - s.x, dy = t.y - s.y, d = Math.hypot(dx, dy) || 1;
      const ux = dx / d, uy = dy / d, end = strong ? R + 3 : R;
      line.setAttribute("x1", s.x + ux * R); line.setAttribute("y1", s.y + uy * R);
      line.setAttribute("x2", t.x - ux * end); line.setAttribute("y2", t.y - uy * end);
    });
    nodes.forEach((n) => n.g.setAttribute("transform", `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`));
  }

  function run() {
    if (still) { for (let i = 0; i < 300 && alpha > 0.005; i++) tick(); draw(); return; }
    if (frame !== null) return;
    const step = () => {
      tick(); draw();
      frame = alpha > 0.005 || target > 0 ? requestAnimationFrame(step) : null;
    };
    frame = requestAnimationFrame(step);
  }

  function resize() {
    W = box.clientWidth || W;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("width", W);
    alpha = Math.max(alpha, 0.1);
    run();
  }

  // --- Interacción: resaltar vecinos, arrastrar, seleccionar ---
  const focus = (n) => {
    svg.classList.toggle("dim", !!n);
    nodes.forEach((m) => m.lift.setAttribute("filter", m === n ? "url(#rg-lift)" : "url(#rg-rest)"));
    nodes.forEach((m) => m.g.classList.toggle("near", !!n && near[n.id].has(m.id)));
    links.forEach((l) => l.line.classList.toggle("near", !!n && l.strong && (l.s === n || l.t === n)));
  };

  nodes.forEach((n) => {
    let start = null;
    n.g.addEventListener("pointerenter", () => focus(n));
    n.g.addEventListener("pointerleave", () => { if (!start) focus(null); });
    n.g.addEventListener("focus", () => focus(n));
    n.g.addEventListener("blur", () => focus(null));
    n.g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(n); } });
    n.g.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      n.g.setPointerCapture(e.pointerId);
      start = { x: e.clientX, y: e.clientY, moved: false };
      n.fx = n.x; n.fy = n.y;
      n.g.classList.add("dragging");
    });
    n.g.addEventListener("pointermove", (e) => {
      if (!start) return;
      if (!start.moved && Math.hypot(e.clientX - start.x, e.clientY - start.y) < 4) return;
      start.moved = true;
      const rect = svg.getBoundingClientRect();
      n.fx = (e.clientX - rect.left) * W / rect.width;
      n.fy = (e.clientY - rect.top) * H / rect.height;
      if (still) { n.x = n.fx; n.y = n.fy; draw(); return; }
      target = 0.3; alpha = Math.max(alpha, 0.3); run();
    });
    const release = () => {
      if (!start) return;
      const moved = start.moved;
      start = null; n.fx = n.fy = null; target = 0;
      n.g.classList.remove("dragging");
      if (moved) { alpha = Math.max(alpha, 0.2); run(); } else pick(n);
    };
    n.g.addEventListener("pointerup", release);
    n.g.addEventListener("pointercancel", release);
  });

  const observer = new ResizeObserver(() => { if (Math.abs(box.clientWidth - W) > 1) resize(); });
  observer.observe(box);
  resize();
  draw();
  if (hadFocus) nodes.find((n) => n.id === data.selected)?.g.focus({ preventScroll: true });

  const stop = () => { if (frame !== null) cancelAnimationFrame(frame); frame = null; observer.disconnect(); };
  parentElement.__stop = stop;
  return stop;
}
"""

_CSS = """
.graph { width: 100%; }
.graph svg { display: block; width: 100%; touch-action: none; user-select: none; }
.graph .edge { transition: opacity .2s; }
.graph .edge.strong { stroke-opacity: .6; }
.graph .edge.weak { stroke-opacity: .25; }
.graph .node { cursor: grab; outline: none; transition: opacity .2s; }
.graph .node.dragging { cursor: grabbing; }
.graph .lift { transform-box: fill-box; transform-origin: center; transition: transform .18s ease-out; }
.graph .node:hover .lift, .graph .node.dragging .lift, .graph .node:focus-visible .lift { transform: scale(1.1); }
.graph .node:focus-visible .body { stroke: var(--st-text-color, #F2F2F2); stroke-width: 2; stroke-dasharray: 3 3; }
.graph text { font: 700 15px "Source Sans Pro", "Source Sans 3", sans-serif; text-anchor: middle;
              dominant-baseline: central; pointer-events: none; }
.graph svg.dim .node:not(.near), .graph svg.dim .edge:not(.near) { opacity: .25; }
.legend { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 18px; margin-top: 6px;
          font-size: 13px; color: var(--st-text-color); opacity: .85; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.legend i { width: 10px; height: 10px; border-radius: 50%; border: 2px solid; box-sizing: border-box; }
@media (prefers-reduced-motion: reduce) { .graph .lift, .graph .node, .graph .edge { transition: none; } }
"""

_component = st.components.v2.component("route_graph", html='<div class="graph"></div><div class="legend"></div>',
                                        css=_CSS, js=_JS)


def _edges(ids: list[str], skills: dict) -> list[tuple[str, str]]:
    """Prerrequisito → habilidad dentro de la ruta, sin aristas redundantes (reducción transitiva)."""
    g = nx.DiGraph()
    g.add_nodes_from(ids)
    g.add_edges_from((p, sid) for sid in ids for p in skills[sid].get("prerrequisitos", []) if p in g and p != sid)
    return list(nx.transitive_reduction(g).edges) if nx.is_directed_acyclic_graph(g) else list(g.edges)


def _levels(ids: list[str], edges: list[tuple[str, str]]) -> dict[str, int]:
    """Nivel topológico de cada habilidad (0 = sin prerrequisitos en la ruta); con ciclos, todas en 0."""
    g = nx.DiGraph(edges)
    g.add_nodes_from(ids)
    if not nx.is_directed_acyclic_graph(g):
        return dict.fromkeys(ids, 0)
    return {sid: depth for depth, layer in enumerate(nx.topological_generations(g)) for sid in layer}


def _weak(ids: list[str], levels: dict[str, int]) -> list[tuple[str, str]]:
    """Liga débil entre habilidades consecutivas (por prioridad) del mismo nivel: agrupa el nivel sin formar una malla."""
    by_level: dict[int, list[str]] = {}
    for sid in ids:
        by_level.setdefault(levels[sid], []).append(sid)
    return [(row[i], row[i + 1]) for row in by_level.values() for i in range(len(row) - 1)]


def route_graph(ordered: list, states: dict[str, str], skills: dict, selected: str | None) -> str | None:
    """Dibuja el grafo y devuelve el id de la habilidad tocada en esta ejecución (o None)."""
    ids = [h.id for h in ordered]
    strong = _edges(ids, skills)
    levels = _levels(ids, strong)
    nodes = [{"id": h.id, "n": h.prioridad, "name": f"{h.prioridad}. {skills[h.id]['nombre']}", "state": states[h.id],
              "level": levels[h.id]} for h in ordered]
    sizes = {"R": config.UI_NODE_RADIUS, "H": config.UI_GRAPH_HEIGHT, "strongW": config.UI_EDGE_STRONG_W,
             "weakW": config.UI_EDGE_WEAK_W, "strongDist": config.UI_LINK_STRONG_DIST, "weakDist": config.UI_LINK_WEAK_DIST}
    colors = {"bg": config.UI_BG, "text": config.UI_TEXT, "accent": config.UI_ACCENT, "states": config.UI_STATE_COLORS}
    legend = [[config.UI_STATE_LABELS[k], c, k != "bloqueada"] for k, c in config.UI_STATE_COLORS.items()]
    result = _component(data={"nodes": nodes, "strong": strong, "weak": _weak(ids, levels), "selected": selected,
                              "sizes": sizes, "colors": colors, "legend": legend},
                        key="route_graph", on_node_change=lambda: None)
    return result.node
