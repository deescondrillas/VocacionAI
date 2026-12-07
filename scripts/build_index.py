#  Franco De Escondrillas ft. Claude Code · 2026-12-06
"""Construye el índice ChromaDB de habilidades a partir de data/skills.json.

Adaptado de `embeber` (A01739410_DB_Vectorial.ipynb): vectoriza el texto de cada nodo y lo
guarda en una colección persistente con distancia coseno. Se ejecuta tras validar el catálogo.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chromadb

import config
from core.catalog import load_skills
from core.skill_index import (catalog_hash, embed, search_skills, skill_document,
                              skill_metadata)
from validate_catalog import _raw_nodes, check_skills, tec_codes


def main() -> int:
    comp = json.loads(config.TEC_COMPETENCIES_FILE.read_text(encoding="utf-8"))
    errors = check_skills(_raw_nodes(), tec_codes(comp))
    if errors:
        print("El catálogo no es válido; no se construye el índice:")
        for e in errors:
            print(f"  - {e}")
        return 1

    t0 = time.perf_counter()
    skills = load_skills()
    cat_hash = catalog_hash()
    ids = list(skills)
    docs = [skill_document(skills[i]) for i in ids]
    metas = [skill_metadata(skills[i], cat_hash) for i in ids]

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        client.delete_collection(config.CHROMA_COLLECTION)
    except Exception:
        pass  # la colección aún no existía
    col = client.create_collection(config.CHROMA_COLLECTION, metadata={"hnsw:space": "cosine"})
    col.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embed(docs).tolist())
    build_s = time.perf_counter() - t0

    print(f"Índice construido: {col.count()} nodos en {build_s:.1f} s")
    print(f"  modelo: {config.EMBEDDING_MODEL}")
    print(f"  ruta:   {config.CHROMA_DIR}")
    print(f"  hash:   {cat_hash}")

    print("\nConsultas de verificación:")
    ok = True
    for query, tipo, prefix in config.SMOKE_QUERIES:
        t1 = time.perf_counter()
        hits = search_skills(query, k=config.SMOKE_TOP, tipo=tipo)
        dt = time.perf_counter() - t1
        top = ", ".join(f"{h['id']} ({h['score']})" for h in hits)
        passed = hits[0]["id"].startswith(prefix)  # criterio: el primer resultado tiene el prefijo
        p_at_3 = sum(h["id"].startswith(prefix) for h in hits)
        ok &= passed
        print(f"  [{'OK' if passed else 'REVISAR'}] {query!r} tipo={tipo} -> {top}  "
              f"p@3 = {p_at_3}/{len(hits)}  [{dt*1000:.0f} ms]")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
