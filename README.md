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
```
git clone https://github.com/deescondrillas/VocacionAI.git
cd VocacionAI
```
Instalar dependencias en entorno virtual
```
python3.12 -m venv .venv && source .venv/bin/activate   # windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Ejecutar la app
```
ollama serve &                       # Abrir Ollama
ollama pull qwen2.5:7b               # ~4.7 GB
streamlit run app/main.py            # abrir (http://localhost:8501)
```

[Video de presentación ejecutiva](https://drive.google.com/drive/folders/1Nb9ij-EaDq0UTpTddHdyBZfMFUr31pbJ)

---

## Estructura del repositorio

```diff
📂 VocacionAI
├─ 📁 .streamlit/
├─ 📁 agent/
├─ 📂 app/
│  ├─ graph.py
+  └─ main.py
├─ 📁 core/
├─ 📁 data/
├─ README.md
├─ config.py
└─ requirements.txt
```
