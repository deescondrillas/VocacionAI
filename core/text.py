#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Utilidades de texto: recorte en límite de palabra."""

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


if __name__ == "__main__":
    sample = ("Aporta a Ingeniería en Tecnologías Computacionales: permite proponer arquitecturas de software "
              "y justificar decisiones técnicas con evidencia medible en proyectos reales.")
    for limit in (60, 90, 120):
        out = truncate_words(sample, limit)
        print(f"[{limit}] ({len(out)}) {out}")
