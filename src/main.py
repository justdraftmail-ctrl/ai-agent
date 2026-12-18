from .agent import ResearchAgent

def main():
    print("Academic Research Agent")
    print("Убедитесь, что Ollama запущен и PDF/онтология проиндексированы.")
    try:
        agent = ResearchAgent()
    except Exception as exc:
        print(f"Не удалось инициализировать агента: {exc}")
        print("Сначала выполните: python -m src.ingest")
        return
    while True:
        try:
            question = input("\nВы: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nЗавершение.")
            break
        if not question:
            continue
        if question.lower() in {"/exit", "exit", "quit"}:
            break
        if question.lower() == "/clear":
            agent.memory.clear_buffer()
            print("История диалога очищена.")
            continue
        try:
            answer, decision, _ = agent.ask_sync(question)
            print(f"\n[Инструменты: {', '.join(decision['tools'])}]")
            print(f"\nАгент:\n{answer}")
        except Exception as exc:
            print(f"Ошибка: {exc}")

if __name__ == "__main__":
    main()
