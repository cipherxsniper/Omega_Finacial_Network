import time
import uuid
import hashlib
import json
from collections import defaultdict, deque


def _hash(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


# =========================================================
# 🔱 OMEGA STREAM PROCESSOR (KAFKA-LIKE EVENT BUS)
# =========================================================

class StreamProcessor:
    def __init__(self):
        # global append-only event log
        self.event_log = deque()

        # subscribers: topic -> handlers
        self.subscribers = defaultdict(list)

        # replay index
        self.index = {}

    # -----------------------------------------------------
    # 📥 PRODUCE EVENT (INGEST)
    # -----------------------------------------------------
    def publish(self, topic, event):
        wrapped = {
            "event_id": str(uuid.uuid4()),
            "topic": topic,
            "event": event,
            "timestamp": time.time(),
            "hash": _hash(event)
        }

        self.event_log.append(wrapped)

        # index for replay
        self.index.setdefault(topic, []).append(wrapped)

        # fanout
        self._fanout(topic, wrapped)

        return wrapped

    # -----------------------------------------------------
    # 📡 SUBSCRIBE
    # -----------------------------------------------------
    def subscribe(self, topic, handler):
        self.subscribers[topic].append(handler)

    # -----------------------------------------------------
    # 🔁 FANOUT ENGINE
    # -----------------------------------------------------
    def _fanout(self, topic, event):
        for handler in self.subscribers.get(topic, []):
            try:
                handler(event)
            except Exception:
                pass

    # -----------------------------------------------------
    # ♻️ REPLAY ENGINE
    # -----------------------------------------------------
    def replay(self, topic=None):
        if topic:
            return self.index.get(topic, [])

        return list(self.event_log)

    # -----------------------------------------------------
    # 📊 STREAM SNAPSHOT
    # -----------------------------------------------------
    def snapshot(self):
        return {
            "total_events": len(self.event_log),
            "topics": list(self.subscribers.keys()),
            "indexed_topics": list(self.index.keys())
        }


def create_stream_processor():
    return StreamProcessor()
