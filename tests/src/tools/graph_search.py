import networkx as nx
from ..config import GRAPH_PATH

class KnowledgeGraphSearch:
    def __init__(self):
        if not GRAPH_PATH.exists():
            raise FileNotFoundError("Граф не найден. Сначала выполните: python -m src.ingest")
        self.graph = nx.read_graphml(GRAPH_PATH, force_multigraph=True)

    def search(self, query, limit=20):
        q = query.lower().replace("ё", "е")
        matched = [n for n in self.graph.nodes if q in str(n).lower().replace("ё", "е")]
        if not matched:
            terms = [t for t in q.split() if len(t) > 3]
            matched = [n for n in self.graph.nodes if any(t in str(n).lower().replace("ё", "е") for t in terms)]
        results = []
        for node in matched[:limit]:
            results.append({"entity": node, "connections": []})
            for _, target, data in self.graph.out_edges(node, data=True):
                results[-1]["connections"].append({"relation": data.get("relation", ""), "target": target})
            for source, _, data in self.graph.in_edges(node, data=True):
                results[-1]["connections"].append({"relation": data.get("relation", ""), "source": source})
        return results

    def related_publications(self, entity_name, limit=10):
        return self.search(entity_name, limit)
