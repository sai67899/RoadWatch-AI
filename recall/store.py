"""Small offline Mem0 index for trusted summaries."""
import os
import re
import zlib
from pathlib import Path

DIM = 2048
LABELS = {"person", "bicycle", "car", "truck", "bus", "motorcycle"}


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

    def search(self, query, clip=None):
        terms = tokens(query)
        if not terms:
            return []
        # Filter the bounded local collection before limiting results. A
        # shared keyword or a hash collision is not evidence of a match.
        rows = self.db.get_all(filters=self.filters, limit=10000)["results"]
        matches = []
        for row in rows:
            text = row["memory"]
            name, sep, details = text.partition(" | ")
            if not sep or (clip is not None and name != clip):
                continue
            if "overlay" in terms:
                event = re.fullmatch(
                    r"([a-z]+) track [0-9]+ overlay change only at frame ([0-9]+) "
                    r"\| prefix [0-9a-f]{64}", details)
                if event and terms <= {"overlay", "change", "only", "at", "frame",
                                       event[1], event[2]}:
                    matches.append(text)
                continue
            match = re.fullmatch(
                r"([a-z]+) track [0-9]+ missing frames ([0-9]+) through ([0-9]+) "
                r"\([0-9]+ frame gap\), (reacquired|unlinked) at frame [0-9]+"
                r"(?: \| skipped repeats (all|[0-9]+(?:,[0-9]+)*))?(?: \| prefix [0-9a-f]{64})?", details)
            if not match:
                continue
            label, start, end, outcome, skipped = match.groups()
            if (terms & {"unlinked", "reacquired"}) - {outcome}:
                continue
            if terms & {"skipped", "repeats"}:
                if not skipped or (skipped != "all" and any(t.isdigit() and t not in skipped.split(",") for t in terms)):
                    continue
            if any(t in LABELS
                   and t != label for t in terms):
                continue
            if any(t.isdigit() and not int(start) <= int(t) <= int(end) for t in terms):
                continue
            if {t for t in terms if not t.isdigit()} <= tokens(text.partition(" | prefix ")[0]):
                matches.append(text)
        return sorted(matches)
