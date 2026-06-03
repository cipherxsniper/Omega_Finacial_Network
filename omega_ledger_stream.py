import asyncio
import json
from omega_event_bus import subscribe

CLIENTS = set()

async def register(ws):
    CLIENTS.add(ws)

async def unregister(ws):
    CLIENTS.discard(ws)

async def broadcast(event):
    dead = []

    for ws in CLIENTS:
        try:
            await ws.send(json.dumps(event))
        except:
            dead.append(ws)

    for d in dead:
        CLIENTS.discard(d)

def attach_stream():
    """
    Hook event bus → websocket broadcaster
    """

    def forward(event):
        asyncio.create_task(broadcast(event))

    subscribe(forward)
