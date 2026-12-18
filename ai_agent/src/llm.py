import requests
from .config import OLLAMA_URL, OLLAMA_MODEL

class OllamaLLM:
    def __init__(self, model: str = OLLAMA_MODEL):
        self.model = model

    def chat(self, messages, temperature=0.1):
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature}
            },
            timeout=180
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    def decide(self, question: str, history: str = "") -> dict:
        prompt = f'''
Ты маршрутизатор инструментов академического агента.
Выбери инструменты для ответа. Верни ТОЛЬКО JSON:
{{"tools":["vector","bm25","graph","openalex"],"reason":"кратко"}}
Доступные инструменты:
- vector: семантический поиск по текстам локальных PDF.
- bm25: поиск точных слов и терминов в локальных PDF.
- graph: поиск по OWL-графу: статьи, авторы, методы, модели, проблемы, метрики.
- openalex: поиск внешних публикаций через OpenAlex.
Выбирай только необходимые инструменты. Обычно 1-3 инструмента.
Если вопрос о конкретных фактах/связях онтологии, выбери graph.
Если вопрос просит объяснить содержание статей, выбери vector и/или bm25.
Если явно просит новые/внешние публикации, выбери openalex.
Контекст диалога: {history[-1500:]}
Вопрос: {question}
'''
        raw = self.chat([{"role": "user", "content": prompt}], temperature=0)
        import json, re
        try:
            match = re.search(r"\{.*\}", raw, re.S)
            data = json.loads(match.group(0)) if match else {}
            allowed = {"vector", "bm25", "graph", "openalex"}
            tools = [x for x in data.get("tools", []) if x in allowed]
            if tools:
                return {"tools": tools, "reason": data.get("reason", "")}
        except Exception:
            pass
        q = question.lower()
        tools = ["vector"]
        if any(x in q for x in ["автор", "метрик", "метод", "модель", "холодн", "связ", "проблем"]):
            tools.append("graph")
        if any(x in q for x in ["openalex", "новые статьи", "внешние публикации", "найди публикации"]):
            tools.append("openalex")
        return {"tools": list(dict.fromkeys(tools)), "reason": "fallback routing"}
