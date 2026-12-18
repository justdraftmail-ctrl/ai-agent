import json
from datetime import datetime, timezone
from pathlib import Path
from .config import MEMORY_PATH

class Memory:
    def __init__(self, path: Path = MEMORY_PATH, buffer_size=8):
        self.path = path
        self.buffer_size = buffer_size
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                self.data = {"messages": [], "episodes": [], "facts": []}
        else:
            self.data = {"messages": [], "episodes": [], "facts": []}

    def add_turn(self, question, answer, observations):
        stamp = datetime.now(timezone.utc).isoformat()
        self.data["messages"].extend([
            {"role": "user", "content": question, "time": stamp},
            {"role": "assistant", "content": answer, "time": stamp}
        ])
        self.data["messages"] = self.data["messages"][-self.buffer_size*2:]
        self.data["episodes"].append({
            "time": stamp, "question": question,
            "answer": answer, "observations": observations
        })
        self.data["episodes"] = self.data["episodes"][-100:]
        self.save()

    def buffer_text(self):
        return "\n".join(f"{m['role']}: {m['content']}" for m in self.data["messages"])

    def recent_episodes(self, limit=3):
        return self.data["episodes"][-limit:]

    def save(self):
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def clear_buffer(self):
        self.data["messages"] = []
        self.save()
