<!-- v1.3.0 | 2026-12-07 | Franco De Escondrillas Vázquez -->
# VocacionAI

Un agente de IA generativa local que convierte el resultado de un test vocacional en una ruta de habilidades para explorar carreras antes de entrar a la universidad.

El alumno contesta 30 preguntas (o empieza con un perfil muestra), recibe una lista de carreras afines que puede reordenar, y obtiene un grafo de 12 habilidades con sus prerrequisitos (al menos 3 transversales y 7 disciplinares). El modelo corre en la computadora con Ollama y nunca recibe texto libre del alumno: solo datos cerrados (puntajes, claves de carrera, estados).

## Cómo correrlo

Requisitos: Python 3.12, [Ollama](https://ollama.com), internet la primera vez y unos 10 GB libres entre dependencias y `qwen2.5:7b`. La primera instalación con `pip` tarda alrededor de 1 minuto, y el primer arranque de la app descarga unos 470 MB del modelo de embeddings y crea el índice en `chroma/`.

```bash
git clone https://github.com/deescondrillas/VocacionAI.git
cd VocacionAI

python3.12 -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

ollama serve &                       # solo si Ollama no está abierto ya (la app de escritorio lo inicia sola);
                                     # espera unos segundos a que levante antes del pull
ollama pull qwen2.5:7b               # ~4.7 GB

streamlit run app/main.py            # abre la URL que imprime Streamlit (por defecto http://localhost:8501)
```

Ejecuta los comandos desde la raíz del repositorio. Las siguientes veces basta con tener Ollama abierto y correr:

```bash
source .venv/bin/activate
streamlit run app/main.py
```

Una ruta tarda alrededor de 1 minuto con Apple Silicon o GPU, y más en CPU. Para ver la ruta de respaldo por reglas sin usar el modelo: `SIMULATE_FAILURE=1 streamlit run app/main.py`.

## Cómo se conectan las piezas

```mermaid
flowchart LR
    app["app/<br/>interfaz Streamlit"] --> agent["agent/<br/>agente + LLM"]
    app --> core["core/<br/>lógica sin LLM"]
    agent --> core
    core --> data[("data/<br/>catálogos")]
    core --> chroma[("chroma/<br/>índice vectorial")]
    agent --> ollama(("Ollama<br/>qwen2.5:7b"))
```

1. **Test → perfil.** `core/interest_test.py` puntúa las respuestas en las seis áreas RIASEC.
2. **Perfil → carreras.** `core/recommender.py` compara el perfil con el vector RIASEC de cada carrera (coseno). Es determinista.
3. **Carreras → ruta.** `agent/agent.py` le pide al LLM una ruta de habilidades. El LLM elige de una lista corta (`core/shortlist.py`) usando herramientas (`agent/tools.py`); el arnés valida el resultado con esquemas (`agent/schemas.py`) y filtros (`agent/guardrails.py`), la completa hasta 12 habilidades (al menos 3 transversales y 7 disciplinares) y la ordena por prerrequisitos. Si el modelo falla, `core/fallback.py` arma la ruta por reglas.

Reglas del código: todas las constantes viven en `config.py`; solo `app/` importa Streamlit; solo `agent/llm.py` llama a un LLM.

## Estructura del repositorio

| Carpeta | Qué hay |
| --- | --- |
| `app/` | `main.py`: los cuatro pasos de la interfaz. `texts.py`: textos y el diagrama de bienvenida. |
| `agent/` | `agent.py` (bucle del agente), `llm.py` (única puerta al modelo), `tools.py`, `schemas.py`, `guardrails.py`, `audit.py` (bitácora sin datos personales). |
| `core/` | Lógica determinista: test, recomendador, catálogo y grafo de habilidades, lista corta, índice vectorial, validación del catálogo, ruta de respaldo. |
| `data/` | Test de intereses, carreras del Tec, vectores RIASEC, habilidades y competencias. Fuentes y licencias en `data/SOURCES.md`. |
| `.streamlit/` | `config.toml`: tema oscuro de la interfaz. |

## Datos

`data/` ya viene listo. Para validarlo tras editarlo: `python -m core.validate_catalog`.

Fuentes de datos y licencias: [data/SOURCES.md](data/SOURCES.md).
