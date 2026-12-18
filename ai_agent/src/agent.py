import asyncio
import json
from .llm import OllamaLLM
from .memory import Memory
from .tools.pdf_search import PaperSearch
from .tools.graph_search import KnowledgeGraphSearch
from .mcp.openalex_client import search_openalex

class ResearchAgent:
    def __init__(self):
        self.llm = OllamaLLM()
        self.memory = Memory()
        self.paper_search = PaperSearch()
        self.graph_search = KnowledgeGraphSearch()

    def _run_local_tool(self, name, question):
        if name == "vector":
            return self.paper_search.vector_search(question)
        if name == "bm25":
            return self.paper_search.bm25_search(question)
        if name == "graph":
            return self.graph_search.search(question)
        return []

    async def ask(self, question):
        history = self.memory.buffer_text()
        decision = self.llm.decide(question, history)
        observations = []
        for tool_name in decision["tools"][:3]:
            try:
                if tool_name == "openalex":
                    result = await search_openalex(question, 5)
                else:
                    result = self._run_local_tool(tool_name, question)
                observations.append({"tool": tool_name, "result": result})
            except Exception as exc:
                observations.append({"tool": tool_name, "error": str(exc)})

        context = json.dumps(observations, ensure_ascii=False, indent=2)
        prompt = f'''
Ты академический ассистент по рекомендательным системам.
Отвечай по-русски. Используй только предоставленные наблюдения.
Не выдумывай факты, авторов, названия статей или страницы.
Если данных недостаточно, прямо скажи об этом.
Для сведений из PDF обязательно указывай имя файла и страницу.
Разделяй факты из локальных статей/онтологии и результаты OpenAlex.
Вопрос: {question}
Выбранные инструменты: {decision["tools"]}
Наблюдения:
{context}
Сформируй структурированный, но краткий ответ.
'''
        answer = self.llm.chat([
            {"role": "system", "content": "Ты аккуратный исследовательский ассистент."},
            {"role": "user", "content": prompt}
        ])
        self.memory.add_turn(question, answer, observations)
        return answer, decision, observations

    def ask_sync(self, question):
        return asyncio.run(self.ask(question))
