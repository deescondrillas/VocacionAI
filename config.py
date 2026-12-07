#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Constantes del proyecto."""

import os
from pathlib import Path

# --- Rutas ---
ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"
CHROMA_DIR = ROOT / "chroma"

INTEREST_TEST_FILE = DATA_DIR / "interest_test.json"
CAREERS_FILE = DATA_DIR / "careers.csv"
TEC_COMPETENCIES_FILE = DATA_DIR / "tec_competencies.json"
SKILLS_FILE = DATA_DIR / "skills.json"

# --- Test de intereses y recomendación de carreras ---
RIASEC = ("R", "I", "A", "S", "E", "C")  # áreas de Holland
N_SUGGESTED_CAREERS_MIN = 5  # carreras mínimas que se sugieren
N_SUGGESTED_CAREERS_MAX = 8  # carreras máximas que se sugieren
PILOT_CAREERS = ("ITC", "LED", "LDI")  # carreras con ruta completa de habilidades
MIN_SUGGEST_SIMILARITY = 0.0  # similitud mínima para sugerir una carrera (más allá del mínimo de carreras)
FLAT_PROFILE_RANGE = 3  # si máx-mín de los puntajes es menor, el perfil es plano
PROFILE_CODE_LETTERS = 3  # letras del código RIASEC por defecto
COMMON_PROFILE_LETTERS = 2  # letras top del alumno que se comparan con las de la carrera
CAREER_TOP_LETTERS = 3  # letras top de la carrera
SIMILARITY_DECIMALS = 3  # decimales de la similitud que se reporta
REORDER_REASONS = ("le apasiona", "buen salario", "cercanía", "presión familiar", "se ve difícil", "otro")

# --- Modelos ---
OLLAMA_MODEL = "qwen2.5:7b"  # modelo local principal
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
CHROMA_COLLECTION = "skills"  # colección de habilidades en ChromaDB
RETRIEVAL_K = 8  # resultados por búsqueda vectorial
RETRIEVAL_K_MAX = 20  # máximo de resultados que una búsqueda puede pedir
CATALOG_HASH_CHARS = 12  # caracteres del sha256 del catálogo que se guardan en el índice
EMBED_BATCH_SIZE = 32  # textos por lote al calcular embeddings

# --- Agente y reintentos ---
MAX_STEPS = 4  # llamadas a herramientas máximas del agente (todas cuentan)
MAX_JSON_RETRIES = 2  # reintentos si la salida JSON no valida
MAX_LLM_CALLS = MAX_STEPS + MAX_JSON_RETRIES + 2  # tope duro de llamadas al modelo por ruta (corta llamadas repetidas sin fin)
API_MAX_ATTEMPTS = 3  # intentos máximos por llamada al modelo
API_BACKOFF_BASE_S = 1  # base en segundos para el backoff exponencial
API_BACKOFF_MAX_S = 10  # espera máxima entre reintentos
LLM_PROVIDER = "ollama"  # proveedor activo de agent/llm.py (único punto de cambio)
LLM_TEMPERATURE = 0  # decodificación determinista
LLM_NUM_CTX = 6144  # ventana de contexto que se pide a Ollama
LLM_KEEP_ALIVE = "30m"  # tiempo que Ollama mantiene el modelo en memoria
LLM_NUM_PREDICT = 1024  # tope de tokens generados por llamada
OBSERVATION_DESC_CHARS = 200  # largo de las descripciones en observaciones de herramientas
LLM_TIMEOUT_S = 120  # espera máxima por llamada al modelo
TOOL_NAMES = ("search_skills", "career_competencies", "prerequisites", "validate_route")  # herramientas del agente
SKILL_STATES = ("bloqueada", "no_iniciada", "en_progreso", "dominada")  # estados autorreportados
MASTERED_STATE = "dominada"  # estado que excluye a una habilidad de la ruta
ROUTE_CAREERS_MIN = 1  # carreras mínimas en una solicitud de ruta
ROUTE_CAREERS_MAX = 8  # carreras máximas en una solicitud de ruta
NON_PILOT_COMPETENCIES_NOTICE = "Carrera sin ruta piloto: sus competencias se muestran, pero el catálogo de habilidades aún no está etiquetado para ella"  # aviso de career_competencies
GENERAL_EDUCATION_MARK = "Educación General"  # área que no es propia de la carrera
COMPETENCY_DESC_MAX_CHARS = 160  # largo de la descripción de una competencia que ve el agente
TRACE_RESULT_MAX_CHARS = 200  # largo del resultado de una herramienta en la traza
OBSERVATION_MAX_CHARS = 3000  # largo máximo de una observación que se devuelve al modelo
LLM_ERROR_MAX_CHARS = 400  # largo del error que se devuelve al modelo
PROGRESS_QUERY_CHARS = 30  # largo de la consulta que se muestra en el mensaje de progreso
ORDER_ERROR_MARK = "antes de su prerrequisito"  # texto de un error de orden en validate_route
RETRYABLE_STATUS_MIN = 500  # desde este código HTTP se reintenta
RETRYABLE_STATUS_TOO_MANY = 429  # también se reintenta

# --- Límites de la ruta y de la salida ---
ROUTE_MIN_SKILLS = 5  # habilidades mínimas en una ruta
ROUTE_MAX_SKILLS = 12  # habilidades máximas en una ruta
ACTIONS_MIN = 3  # acciones sugeridas mínimas
ACTIONS_MAX = 5  # acciones sugeridas máximas
REASON_MAX_CHARS = 180  # largo máximo de la justificación de una habilidad
SUMMARY_MAX_CHARS = 300  # largo máximo del resumen de la ruta

# --- Catálogo y verificación ---
SKILL_DESC_MIN_WORDS = 30  # palabras mínimas por descripción de habilidad
SKILL_DESC_MAX_WORDS = 200  # palabras máximas por descripción de habilidad
SKILLS_MIN = 40  # nodos mínimos del catálogo de habilidades
SKILLS_MAX = 50  # nodos máximos del catálogo de habilidades
SKILL_LEVELS = (1, 2, 3)  # niveles de dificultad de un nodo
SKILL_TYPES = ("académica", "blanda")  # tipos de habilidad
SKILL_ID_PATTERN = r"^(MAT|COM|ING|DIG|CIE|SOC|HUM|AUT|PEN|CRE|COL|CMU|RES)-\d{2}$"  # formato del id de habilidad
SKILL_FIELDS = {"id": str, "nombre": str, "descripcion": str, "tipo": str, "nivel": int,
                "prerrequisitos": list, "competencias_tec": list, "carreras": list, "fuente": str}  # campos y tipos de un nodo
SOFT_SKILL_COMPETENCY_PREFIX = "SEG"  # toda habilidad blanda liga al menos un código SEG
PILOT_MIN_SKILLS = 10  # nodos mínimos por carrera piloto
MAX_DIRECT_PREREQS = 3  # prerrequisitos directos máximos por nodo
N_COMPETENCIES = 7  # competencias transversales del Tec
N_SUBCOMPETENCIES = 20  # subcompetencias transversales del Tec
N_INTEREST_ITEMS = 30  # reactivos del test de intereses
ITEMS_PER_AREA = 5  # reactivos por área RIASEC
INTEREST_SCALE = (1, 2, 3, 4, 5)  # valores de la escala del test
RIASEC_MIN = 1  # mínimo del vector RIASEC de una carrera
RIASEC_MAX = 7  # máximo del vector RIASEC de una carrera
CIP_PATTERN = r"^\d{2}\.\d{4}$"  # formato 'NN.NNNN'

# --- Pruebas y reproducibilidad ---
SIMULATE_FAILURE = os.getenv("SIMULATE_FAILURE", "0") == "1"  # fuerza fallas para probar reintentos y fallback
SEED = 42  # semilla para resultados reproducibles

# --- Ruta por reglas (core/fallback.py) y habilidades relacionadas ---
FALLBACK_ACADEMIC = 5  # académicas de la ruta por reglas
FALLBACK_SOFT = 2  # blandas de la ruta por reglas
MIN_TOP_CAREER_SKILLS = 3  # habilidades mínimas ligadas a la primera carrera si es piloto
MIN_TOP_CAREER_ACADEMIC = 2  # de ellas, académicas mínimas (las blandas compartidas no bastan)
FALLBACK_SOFT_WEIGHT = 0.5  # peso de una habilidad blanda para una carrera sin ruta piloto
GENERAL_MAX_LEVEL = 2  # nivel máximo de las académicas generales que se sugieren a carreras sin piloto
FALLBACK_SUMMARY = "Ruta generada por reglas, sin IA: prioriza las habilidades que comparten tus carreras, en orden de prerrequisitos."
FALLBACK_REASON = "Aporta a {carreras}: {descripcion}"  # plantilla del motivo de la ruta por reglas

# --- Lista corta curada (core/fallback.py) ---
SHORTLIST_SIZE = 15  # candidatas que ve el agente
SHORTLIST_TOP_ACADEMIC = 6  # académicas de la primera carrera piloto que siempre entran
SHORTLIST_MAX_SOFT = 4  # blandas máximas en la lista corta
SHORTLIST_PREREQ_SLACK = 3  # candidatas extra permitidas para agregar prerrequisitos directos faltantes
ROUTE_TARGET_MIN = 6  # habilidades que el prompt pide como mínimo (la validez sigue siendo ROUTE_MIN_SKILLS)
ROUTE_TARGET_MAX = 8  # habilidades que el prompt pide como máximo
ROUTE_TARGET_TOTAL = 12  # habilidades de la ruta final tras la ampliación determinista (≤ ROUTE_MAX_SKILLS)
MIN_SOFT_IN_ROUTE = 3  # cuota de blandas (transversales) en la ruta ampliada
MIN_ACADEMIC_IN_ROUTE = 7  # cuota de académicas (disciplinares) en la ruta ampliada
EXPANSION_FIX_TYPE = "ampliado"  # tipo del paso de traza de la ampliación (no cuenta como corrección del modelo)

# --- App (Streamlit) ---
ITEMS_PER_PAGE = 10  # reactivos del test por página

# --- Guardrails, defensa contra inyección y bitácora (agent/guardrails.py, agent/audit.py) ---
GUARDRAIL_PROMISE_PATTERNS = (  # promesas de admisión o éxito; se aplican a texto en minúsculas y sin acentos
    r"\bgarantiz\w*", r"\bvas a (?:entrar|ingresar|ser admitid\w*|quedar)", r"\bte (?:van a )?admitir\w*",
    r"\basegura(?:s|mos)? (?:tu|el|su) (?:admision|ingreso|lugar|exito)", r"\bexito asegurado",
    r"\bseguro que (?:entras|ingresas|te admiten|quedas)", r"\b100 ?%", r"\bcien por ciento",
)
GUARDRAIL_PII_PATTERNS = (  # correo, teléfono (10 o más dígitos), CURP y URL
    r"[\w.+-]+@[\w-]+\.[\w.-]+", r"(?:\+?\d[\s\-().]?){10,}",
    r"\b[a-z]{4}\d{6}[hm][a-z]{5}[a-z0-9]\d\b", r"https?://|\bwww\.",
)
GUARDRAIL_LANGUAGE_PATTERNS = (  # lenguaje inadecuado (lista corta, sin acentos)
    r"\b(?:mierda|pendej\w*|idiota|estupid\w*|imbecil\w*|puta\w*|verga|chingar\w*|cabron\w*|culer\w*)\b",
)
GUARDRAIL_STEREOTYPE_PATTERNS = (  # carreras o habilidades ligadas a un género
    r"\bpara (?:mujeres|hombres|ninas|ninos)\b", r"\bpropi[oa]s? de (?:mujeres|hombres)\b",
    r"\bcarreras? de (?:hombres|mujeres)\b",
)
GUARDRAIL_NEUTRAL_SUMMARY = "Ruta de habilidades sugerida según tus carreras de interés, de la más urgente a la menos urgente."
INJECTION_PATTERNS = (  # heurísticas de inyección de prompt en datos del catálogo (texto sin acentos)
    r"\bignora (?:todas )?(?:las|tus) instrucciones", r"\bolvida\b", r"system prompt", r"\beres ahora\b",
    r"\bresponde solo\b", r"</?(?:system|assistant)>", r"###",
)
TOOL_DATA_OPEN = "<<DATOS_HERRAMIENTA>>"  # delimitador de apertura de una observación de herramienta
TOOL_DATA_CLOSE = "<<FIN_DATOS>>"  # delimitador de cierre
AUDIT_LOG_FILE = RESULTS_DIR / "logs" / "routes.jsonl"  # bitácora de auditoría (una línea JSON por ejecución)
AUDIT_HASH_CHARS = 12  # caracteres del sha256 del perfil que se guardan en la bitácora
HARNESS_FIX_TYPES = ("deduplicado", "desanclado", "completado", "cobertura", "reordenado", EXPANSION_FIX_TYPE)  # correcciones del arnés

# --- Interfaz (app/main.py; los colores repiten .streamlit/config.toml) ---
UI_BG, UI_TEXT, UI_ACCENT = "#0E1117", "#F2F2F2", "#DBD1BD"  # fondo, texto y acento
UI_STATE_COLORS = {"bloqueada": "#6E6E73", "no_iniciada": "#F2F2F2", "en_progreso": "#DBD1BD", "dominada": "#D9B68C"}  # relleno del nodo por estado (contorno si está bloqueada)
UI_STATE_LABELS = {"bloqueada": "Bloqueada", "no_iniciada": "No iniciada", "en_progreso": "En progreso", "dominada": "Dominada"}  # nombre visible de cada estado
UI_SEED_CAREERS = 6  # carreras sugeridas al inicio; deja lugar para agregar con + hasta ROUTE_CAREERS_MAX
UI_SAMPLE_CAREER = "ITC"  # carrera fijada en 1.º con el perfil muestra
UI_SAMPLE_SCORES = {"R": 10, "I": 24, "A": 9, "S": 8, "E": 9, "C": 13}  # perfil muestra I/C (caso C01 de eval/cases.json)
UI_DIAGRAM_HEIGHT = 235  # alto en px del diagrama de bienvenida (SVG 740x240 a ~700 px de ancho)
UI_PROFILE_CHART_HEIGHT = 150  # alto en px de la gráfica RIASEC
UI_GRAPH_HEIGHT = 380  # alto en px del lienzo del grafo de la ruta
UI_NODE_RADIUS = 17  # radio en px de todos los nodos del grafo (igual sin importar el número)
UI_EDGE_STRONG_W, UI_EDGE_WEAK_W = 1.5, 0.75  # grosor de la liga de prerrequisito y de la liga entre habilidades del mismo nivel
UI_LINK_STRONG_DIST, UI_LINK_WEAK_DIST = 66, 90  # largo en reposo de cada tipo de liga en la simulación de fuerzas
UI_NOTES_HEIGHT = 110  # alto en px del cuadro de notas de la ficha
