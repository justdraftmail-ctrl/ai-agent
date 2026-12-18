import json
import re
from pathlib import Path
import fitz
import chromadb
from sentence_transformers import SentenceTransformer
from rdflib import Graph
import networkx as nx

from .config import (
    PDF_DIR, ONTOLOGY_PATH, CHUNKS_PATH, CHROMA_PATH,
    GRAPH_PATH, EMBEDDING_MODEL
)

def split_text(text: str, chunk_size=1100, overlap=180):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks

def extract_pdfs():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    records = []
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"В {PDF_DIR} нет PDF-файлов.")
    for pdf_path in pdfs:
        doc = fitz.open(pdf_path)
        for page_index, page in enumerate(doc):
            text = page.get_text("text")
            for chunk_index, chunk in enumerate(split_text(text)):
                records.append({
                    "id": f"{pdf_path.stem}-p{page_index+1}-c{chunk_index+1}",
                    "filename": pdf_path.name,
                    "page": page_index + 1,
                    "chunk": chunk_index + 1,
                    "text": chunk
                })
        doc.close()
    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Извлечено фрагментов: {len(records)} -> {CHUNKS_PATH}")
    if not records:
        print("Внимание: текст не извлечён. Возможно, PDF — сканы; потребуется OCR.")
    return records

def build_vector_index(records):
    if not records:
        return
    print(f"Загружаю embedding-модель: {EMBEDDING_MODEL}")
    model = SentenceTransformer(EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    try:
        client.delete_collection("research_papers")
    except Exception:
        pass
    collection = client.create_collection("research_papers", metadata={"hnsw:space": "cosine"})
    batch_size = 64
    for start in range(0, len(records), batch_size):
        batch = records[start:start+batch_size]
        embeddings = model.encode([x["text"] for x in batch], normalize_embeddings=True).tolist()
        collection.add(
            ids=[x["id"] for x in batch],
            documents=[x["text"] for x in batch],
            metadatas=[{"filename": x["filename"], "page": x["page"], "chunk": x["chunk"]} for x in batch],
            embeddings=embeddings
        )
    print(f"ChromaDB: индекс создан, записей: {collection.count()}")

def local_name(uri):
    value = str(uri)
    return value.rsplit("#", 1)[-1].rsplit("/", 1)[-1]

def build_knowledge_graph():
    if not ONTOLOGY_PATH.exists():
        raise FileNotFoundError(f"Не найден файл онтологии: {ONTOLOGY_PATH}")
    rdf = Graph()
    rdf.parse(str(ONTOLOGY_PATH))
    nx_graph = nx.MultiDiGraph()
    for s, p, o in rdf:
        source, relation, target = local_name(s), local_name(p), local_name(o)
        nx_graph.add_node(source)
        nx_graph.add_node(target)
        nx_graph.add_edge(source, target, relation=relation)
    GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(nx_graph, GRAPH_PATH)
    print(f"Граф знаний: {nx_graph.number_of_nodes()} узлов, {nx_graph.number_of_edges()} связей -> {GRAPH_PATH}")

def main():
    records = extract_pdfs()
    build_vector_index(records)
    build_knowledge_graph()
    print("Индексация завершена.")

if __name__ == "__main__":
    main()
