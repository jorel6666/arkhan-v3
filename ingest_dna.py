"""
ARKHAN DNA Ingestion Script
============================
Carga los modulos de ADN desde el archivo JSONL a ChromaDB
para que Arkhan pueda usar RAG con su conocimiento de arquitectura.

Uso:
    python ingest_dna.py
    python ingest_dna.py --file data/raw/arkhan_architecture_dna.jsonl
"""
import json
import sys
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def resolve_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    return BASE_DIR / p


def main():
    # Cargar config
    config_path = BASE_DIR / "config.yaml"
    if not config_path.exists():
        print("[ERROR] config.yaml no encontrado")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if not config.get("memory", {}).get("enabled", False):
        print("[ERROR] La memoria vectorial esta desactivada en config.yaml")
        print("        Cambia 'memory.enabled' a true")
        sys.exit(1)

    # Determinar archivo de entrada
    jsonl_file = BASE_DIR / "data" / "raw" / "arkhan_architecture_dna.jsonl"
    if len(sys.argv) > 2 and sys.argv[1] == "--file":
        jsonl_file = Path(sys.argv[2])

    if not jsonl_file.exists():
        print(f"[ERROR] Archivo no encontrado: {jsonl_file}")
        sys.exit(1)

    # Inicializar ChromaDB
    try:
        import chromadb
    except ImportError:
        print("[ERROR] ChromaDB no instalado. Ejecuta: pip install chromadb")
        sys.exit(1)

    persist_dir = resolve_path(
        config["memory"].get("persist_directory", "data/chromadb")
    )
    persist_dir.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(persist_dir))
    collection_name = config["memory"].get("dna_collection_name", "arkhan_dna")
    collection = client.get_or_create_collection(name=collection_name)

    # Leer y cargar modulos
    print(f"[...] Leyendo modulos desde: {jsonl_file}")
    modules = []
    with open(jsonl_file, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    modules.append(json.loads(line))
                except json.JSONDecodeError as e:
                    print(f"[AVISO] Linea invalida: {e}")

    if not modules:
        print("[ERROR] No se encontraron modulos en el archivo")
        sys.exit(1)

    print(f"[OK] {len(modules)} modulos leidos")

    # Cargar en ChromaDB en lotes de 100
    batch_size = 100
    loaded = 0

    for i in range(0, len(modules), batch_size):
        batch = modules[i:i + batch_size]
        documents = []
        ids = []
        metadatas = []

        for mod in batch:
            mod_id = mod.get("module_id", f"MOD-{i + len(documents)}")
            doc_text = (
                f"Modulo: {mod.get('name', 'Sin nombre')}\n"
                f"ID: {mod_id}\n"
                f"Tipo: {mod.get('type', 'desconocido')}\n"
                f"Descripcion: {mod.get('description', 'Sin descripcion')}\n"
                f"Dependencias: {', '.join(mod.get('dependencies', [])) or 'ninguna'}"
            )
            documents.append(doc_text)
            ids.append(mod_id)
            metadatas.append({
                "type": mod.get("type", "unknown"),
                "name": mod.get("name", ""),
            })

        # Evitar duplicados: intentar eliminar IDs existentes
        try:
            existing = collection.get(ids=ids)
            if existing and existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception:
            pass

        collection.add(documents=documents, ids=ids, metadatas=metadatas)
        loaded += len(batch)
        print(f"[...] {loaded}/{len(modules)} modulos cargados")

    print(f"\n[OK] {loaded} modulos cargados en ChromaDB (coleccion: {collection_name})")
    print(f"     Directorio: {persist_dir}")


if __name__ == "__main__":
    main()
