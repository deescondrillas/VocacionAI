#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Textos de la interfaz (español)."""

STEPS = ("Bienvenida", "Test", "Carreras", "Ruta")

WELCOME_DIAGRAM = '''
<style>
html,body{margin:0;padding:0;background:transparent;}
svg{display:block;width:100%;height:auto;}
.t{width:100%;height:100%;display:flex;align-items:center;justify-content:center;text-align:center;box-sizing:border-box;padding:8px 12px;color:#F2F2F2;font:14px/1.3 "Source Sans Pro","Source Sans 3",sans-serif;}
</style>
<svg viewBox="0 0 800 300" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Flujo: test o perfil muestra, lista de carreras sugeridas, ruta de preparación">
  <rect x="0.5" y="0.5" width="799" height="299" rx="8" fill="#1B1C22" stroke="#2A2B33"/>
  <g fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="40" y="40" width="186" height="100" rx="10" stroke="#F2F2F2"/>
    <rect x="40" y="160" width="186" height="100" rx="10" stroke="#DBD1BD"/>
    <rect x="307" y="40" width="186" height="220" rx="10" stroke="#F2F2F2"/>
    <rect x="574" y="40" width="186" height="220" rx="10" stroke="#F2F2F2"/>
    <path d="M226 210 H256 Q266 210 266 200 V160 Q266 150 276 150 H295" stroke="#DBD1BD"/>
    <path d="M226 90 H256 Q266 90 266 100 V140 Q266 150 276 150 H295" stroke="#F2F2F2"/>
    <path d="M493 150 H562" stroke="#F2F2F2"/>
    <path d="M307 150 L295 143 V157 Z" stroke="#F2F2F2" fill="#1B1C22"/>
    <path d="M574 150 L562 143 V157 Z" stroke="#F2F2F2" fill="#1B1C22"/>
  </g>
  <foreignObject x="40" y="40" width="186" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Hacer test vocacional (30 preguntas)</div></foreignObject>
  <foreignObject x="40" y="160" width="186" height="100"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Empezar con un perfil muestra</div></foreignObject>
  <foreignObject x="307" y="40" width="186" height="220"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Lista de carreras sugeridas según los resultados</div></foreignObject>
  <foreignObject x="574" y="40" width="186" height="220"><div xmlns="http://www.w3.org/1999/xhtml" class="t">Creación de una ruta de preparación para explorar esas carreras</div></foreignObject>
</svg>
'''

RIASEC_NAMES = {"R": "Realista", "I": "Investigador", "A": "Artístico", "S": "Social", "E": "Emprendedor", "C": "Convencional"}


AI_LABEL = "Sugerencia de IA; puedes descartarla"
FALLBACK_INFO = "Ruta generada por reglas (el modelo no respondió)"
STATE_LABELS = {"bloqueada": "Bloqueada", "disponible": "Disponible", "en_progreso": "En progreso", "dominada": "Dominada"}
FRIENDLY_ERROR = "Algo salió mal y no pudimos completar la acción. Intenta de nuevo; si sigue fallando, usa el botón Reiniciar arriba a la derecha."
