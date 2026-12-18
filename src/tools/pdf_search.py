import json
from rank_bm25 import BM25Okapi
import chromadb
from sentence_transformers import SentenceTransformer
from ..config import CHUNKS_PATH, CHROMA_PATH, EMBEDDING_MODEL

class PaperSearch:
    def __init__(self):
        if not CHUNKS_PATH.exists():
            raise FileNotFoundError("Сначала выполните: python -m src.ingest")
        self.records = [json.loads(x) for x in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.tokens = [self._tokenize(x["text"]) for x in self.records]
        self.bm25 = BM25Okapi(self.tokens) if self.tokens else None
        self.embedding_model = None
        self.collection = None
        try:
            self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
            client = chromadb.PersistentClient(path=str(CHROMA_PATH))
            self.collection = client.get_collection("research_papers")
        except Exception as e:
            print(f"Векторный индекс недоступен: {e}")

    @staticmethod
    def _tokenize(text):
        return text.lower().replace("ё", "е").split()

    @staticmethod
    def _format(record, score=None):
        label = f"[{record['filename']}, стр. {record['page']}]"
        return {"source": label, "text": record["text"], "score": score}

    def bm25_search(self, query, k=5):
        if not self.bm25:
            return []
        scores = self.bm25.get_scores(self._tokenize(query))
        indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [self._format(self.records[i], float(scores[i])) for i in indices if scores[i] > 0]

    def vector_search(self, query, k=5):
        if self.collection is None or self.embedding_model is None:
            return []
        embedding = self.embedding_model.encode([query], normalize_embeddings=True).tolist()
        result = self.collection.query(query_embeddings=embedding, n_results=min(k, self.collection.count()))
        output = []
        for text, meta, distance in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
            output.append({
                "source": f"[{meta['filename']}, стр. {meta['page']}]",
                "text": text,
                "score": float(1-distance)
            })
        return output
