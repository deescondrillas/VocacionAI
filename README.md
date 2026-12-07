<!-- v1.3.0 | 2026-12-07 | Franco De Escondrillas Vázquez -->
# VocacionAI

---

```mermaid
flowchart LR
    app["app/<br/>interfaz Streamlit"] --> agent["agent/<br/>agente + LLM"]
    app --> core["core/<br/>lógica sin LLM"]
    agent --> core
    core --> data[("data/<br/>catálogos")]
    core --> chroma[("chroma/<br/>índice vectorial")]
    agent --> ollama(("Ollama<br/>qwen2.5:7b"))
```

---

## Ejecución

Clonar el repositorio
```bash
git clone https://github.com/deescondrillas/VocacionAI.git
cd VocacionAI
```
Instalar dependencias en entorno virtual
```bash
python3.12 -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Ejecutar la app
```bash
ollama serve &                       # Abrir Ollama
ollama pull qwen2.5:7b               # ~4.7 GB
streamlit run app/main.py            # abrir (http://localhost:8501)
```

---

## Estructura del repositorio

```
📂 VocacionAI
├─ README.md
├─ config.py
├─ requirements.txt
├─ 📁 .streamlit/
├─ 📂 agent/
│  ├─ agent.py
│  ├─ audit.py
│  ├─ guardrails.py
│  ├─ llm.py
│  ├─ schemas.py
│  └─ tools.py
├─ 📂 app/
│  ├─ graph.py
│  └─ main.py
├─ 📂 core/
│  ├─ catalog.py
│  ├─ fallback.py
│  ├─ recommender.py
│  ├─ skill_index.py
│  └─ validate_catalog.py
└─ 📁 data/
```
