<!-- v1.2.0 | 2026-12-07 | Franco De Escondrillas Vázquez -->
# VocacionAI

Un agente de IA generativa local que convierte el resultado de un test vocacional en una ruta de habilidades para explorar carreras antes de entrar a la universidad.

El alumno contesta 30 preguntas (o empieza con un perfil muestra), recibe una lista de carreras afines que puede reordenar, y obtiene un grafo de 12 habilidades con sus prerrequisitos (al menos 3 transversales y 7 disciplinares). El modelo corre en la computadora con Ollama y nunca recibe texto libre del alumno: solo datos cerrados (puntajes, claves de carrera, estados).

## Cómo correrlo

Requisitos: Python 3.12, [Ollama](https://ollama.com), internet la primera vez y unos 10 GB libres entre dependencias y `qwen2.5:7b`. La primera instalación con `pip` tarda alrededor de 1 minuto, y `build_index.py` descarga unos 470 MB del modelo de embeddings la primera vez.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

ollama serve &                       # solo si Ollama no está abierto ya (la app de escritorio lo inicia sola);
                                     # espera unos segundos a que levante antes del pull
ollama pull qwen2.5:7b               # ~4.7 GB

python scripts/validate_catalog.py   # valida data/ (sale con código 1 si hay errores)
python scripts/build_index.py        # crea el índice vectorial en chroma/ (descarga el modelo de embeddings)
streamlit run app/main.py            # abre la URL que imprime Streamlit (por defecto http://localhost:8501)
```

Una ruta tarda alrededor de 1 minuto con Apple Silicon o GPU, y más en CPU.

`jupyter`, `matplotlib`, `openpyxl` y `scipy` en `requirements.txt` solo se usan en los notebooks y la evaluación del proyecto completo; la app no los necesita.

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
| `core/` | Lógica determinista: test, recomendador, catálogo y grafo de habilidades, lista corta, índice vectorial, ruta de respaldo. |
| `data/` | Test de intereses, carreras del Tec, vectores RIASEC, habilidades y competencias. Fuentes y licencias en `data/SOURCES.md`. |
| `scripts/` | Validar el catálogo y construir el índice. Los `fetch_*` y `build_careers_riasec.py` regeneran `data/` desde las fuentes originales. `demo_agent.py` prueba el agente por consola. |

## Regenerar los datos (opcional)

`data/` ya viene listo. Para reconstruirlo desde las fuentes públicas: `python scripts/fetch_tec_careers.py`, `python scripts/fetch_onet.py` y `python scripts/build_careers_riasec.py`; después, `validate_catalog.py` y `build_index.py`.

Fuentes de datos y licencias: [data/SOURCES.md](data/SOURCES.md).
