from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import DefaultDict


class InboxBus:
    def __init__(self) -> None:
        self._queues: DefaultDict[str, set[asyncio.Queue[str]]] = defaultdict(set)

    def subscribe(self, inbox_id: str) -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
        self._queues[inbox_id].add(q)
        return q

    def unsubscribe(self, inbox_id: str, q: asyncio.Queue[str]) -> None:
        self._queues[inbox_id].discard(q)
        if not self._queues[inbox_id]:
            self._queues.pop(inbox_id, None)

    async def publish(self, inbox_id: str, event: str) -> None:
        for q in list(self._queues.get(inbox_id, set())):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                # Drop events if a client is too slow.
                pass


bus = InboxBus()
