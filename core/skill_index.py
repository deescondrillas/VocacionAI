#  Franco De Escondrillas ft. Claude Code · 2026-12-07
"""Índice vectorial de habilidades en ChromaDB y búsqueda semántica (herramienta buscar_habilidades).

Adaptado de `embeber` y `recuperar` (A01739410_DB_Vectorial.ipynb): mismo modelo con vectores
normalizados y consulta por coseno con filtro `where`; el score es 1 - distancia.
Determinista: no usa ningún LLM.
"""

import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb
import numpy as np

import config
from core.catalog import load_skills


@lru_cache(maxsize=1)
def get_embedder():
    """SentenceTransformer cargado una sola vez."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBEDDING_MODEL)


def embed(texts: list[str]) -> np.ndarray:
    """Embeddings normalizados (como `embeber` del notebook), forma (n, dim)."""
    return get_embedder().encode(list(texts), normalize_embeddings=True,
                                 batch_size=config.EMBED_BATCH_SIZE)


def get_collection(create: bool = True):
    """Colección persistente con distancia coseno. Con create=False lanza si no existe."""
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    if create:
        return client.get_or_create_collection(config.CHROMA_COLLECTION,
                                               metadata={"hnsw:space": "cosine"})
    return client.get_collection(config.CHROMA_COLLECTION)


def catalog_hash(path: Path = config.SKILLS_FILE) -> str:
    """Primeros caracteres del sha256 de los bytes del catálogo."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:config.CATALOG_HASH_CHARS]


def skill_document(node: dict) -> str:
    """Texto que se embebe de un nodo."""
    return f"{node['nombre']}. {node['descripcion']}"


def skill_metadata(node: dict, cat_hash: str) -> dict:
    """Metadatos de Chroma (solo escalares: las carreras van separadas por coma)."""
    return {"skill_id": node["id"], "tipo": node["tipo"], "nivel": node["nivel"], "carreras": ",".join(node["carreras"]),
            "fuente": node["fuente"], "catalog_hash": cat_hash}


def _missing_index() -> RuntimeError:
    return RuntimeError("El índice de habilidades no existe o está vacío. "
                        "Ejecuta: python -m core.skill_index")


def search_skills(query: str, k: int = config.RETRIEVAL_K, tipo: str | None = None,
                  ids: list[str] | None = None) -> list[dict]:
    """Las k habilidades más cercanas a la consulta, ordenadas por score descendente.

    Con `ids`, la búsqueda se restringe a esas habilidades (filtro `skill_id` de Chroma).

    Cada resultado: {id, nombre, descripcion, tipo, nivel, score}, con score = 1 - distancia coseno.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("La consulta no puede estar vacía.")
    if tipo is not None and tipo not in config.SKILL_TYPES:
        raise ValueError(f"tipo inválido: {tipo!r}. Opciones: {', '.join(config.SKILL_TYPES)}.")
    if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= config.RETRIEVAL_K_MAX:
        raise ValueError(f"k debe ser un entero entre 1 y {config.RETRIEVAL_K_MAX}.")
    try:
        col = get_collection(create=False)
    except Exception as exc:  # chromadb lanza distintos errores según la versión
        raise _missing_index() from exc
    if col.count() == 0:
        raise _missing_index()
    filters = ([{"tipo": tipo}] if tipo else []) + ([{"skill_id": {"$in": list(ids)}}] if ids is not None else [])
    if ids is not None and not ids:
        return []
    where = filters[0] if len(filters) == 1 else {"$and": filters} if filters else None
    res = col.query(query_embeddings=embed([query]).tolist(), n_results=min(k, col.count()),
                    where=where,
                    include=["documents", "metadatas", "distances"])
    out = []
    for sid, doc, meta, dist in zip(res["ids"][0], res["documents"][0],
                                    res["metadatas"][0], res["distances"][0]):
        nombre, _, descripcion = doc.partition(". ")
        out.append({"id": sid, "nombre": nombre, "descripcion": descripcion, "tipo": meta["tipo"],
                    "nivel": meta["nivel"], "score": round(1 - dist, 3)})
    return sorted(out, key=lambda r: r["score"], reverse=True)


def index_is_stale() -> bool:
    """True si el índice no existe o se construyó con otra versión de skills.json."""
    try:
        col = get_collection(create=False)
        stored = col.get(limit=1, include=["metadatas"])["metadatas"]
    except Exception:
        return True
    return not stored or stored[0].get("catalog_hash") != catalog_hash()


def build_index() -> int:
    """Valida el catálogo, reconstruye la colección y devuelve cuántos nodos guardó."""
    from core.validate_catalog import _raw_nodes, check_skills, tec_codes

    comp = json.loads(config.TEC_COMPETENCIES_FILE.read_text(encoding="utf-8"))
    errors = check_skills(_raw_nodes(), tec_codes(comp))
    if errors:
        raise ValueError("El catálogo no es válido: " + "; ".join(errors))

    skills = load_skills()
    cat_hash = catalog_hash()
    ids = list(skills)
    docs = [skill_document(skills[i]) for i in ids]

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        client.delete_collection(config.CHROMA_COLLECTION)
    except Exception:
        pass  # la colección aún no existía
    col = client.create_collection(config.CHROMA_COLLECTION, metadata={"hnsw:space": "cosine"})
    col.upsert(ids=ids, documents=docs, embeddings=embed(docs).tolist(),
               metadatas=[skill_metadata(skills[i], cat_hash) for i in ids])
    return col.count()


if __name__ == "__main__":
    print(f"Índice construido: {build_index()} nodos")
