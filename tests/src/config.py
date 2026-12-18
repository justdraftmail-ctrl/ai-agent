from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def project_path(env_name: str, default: str) -> Path:
    value = os.getenv(env_name, default)
    path = Path(value)
    return path if path.is_absolute() else ROOT / path

PDF_DIR = project_path("PDF_DIR", "data/pdf")
ONTOLOGY_PATH = project_path("ONTOLOGY_PATH", "data/ontology.owl")
CHUNKS_PATH = project_path("CHUNKS_PATH", "data/processed/chunks.jsonl")
CHROMA_PATH = project_path("CHROMA_PATH", "data/chroma")
MEMORY_PATH = project_path("MEMORY_PATH", "data/memory.json")
GRAPH_PATH = ROOT / "data/processed/knowledge_graph.graphml"

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OPENALEX_EMAIL = os.getenv("OPENALEX_EMAIL", "")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
