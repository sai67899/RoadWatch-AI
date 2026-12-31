"""Small offline Mem0 index for trusted summaries."""
import os
import re
import zlib
from pathlib import Path

DIM = 2048


def tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class LocalFeatures:
    """Binary word features. No model download or hosted embedding API."""

    def embed(self, text, memory_action=None):
        vector = [0.0] * DIM
        for word in tokens(text):
            vector[zlib.crc32(word.encode()) % DIM] = 1.0
        return vector

    def embed_batch(self, texts, memory_action=None):
        return [self.embed(text) for text in texts]


class Store:
    def __init__(self, directory, scope):
        os.environ["MEM0_TELEMETRY"] = "false"
        from mem0 import Memory

        root = Path(directory).expanduser().resolve()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.scope = scope
        self.filters = {"user_id": scope}
        # Mem0 initializes provider clients even with inference disabled.
        offline = {"api_key": "unused", "openai_base_url": "http://127.0.0.1:1/v1"}
        self.db = Memory.from_config({
            "history_db_path": str(root / "history.sqlite"),
            "llm": {"provider": "openai", "config": offline.copy()},
            "embedder": {"provider": "openai", "config": offline.copy()},
            "vector_store": {"provider": "qdrant", "config": {
                "path": str(root / "vectors"), "on_disk": True,
                "collection_name": scope, "embedding_model_dims": DIM}},
        })
        self.db.embedding_model = LocalFeatures()

    def add(self, summaries):
        known = {r["memory"] for r in self.db.get_all(
            filters=self.filters, limit=10000)["results"]}
        count = 0
        for summary in summaries:
            if summary not in known:
                self.db.add(summary, user_id=self.scope, infer=False)
                known.add(summary)
                count += 1
        return count

    def search(self, query):
        if not tokens(query):
            return []
        rows = self.db.search(query, filters=self.filters, top_k=10)["results"]
        return [row["memory"] for row in rows
                if tokens(query) & tokens(row["memory"])][:3]
