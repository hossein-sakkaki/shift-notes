"""Exercise an already running local instance with two browser-like listeners."""

import asyncio
import json
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from websockets.asyncio.client import connect

origin = "http://127.0.0.1:8000"


def request(payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    try:
        with urlopen(
            Request(
                origin + "/notes/", data=data, headers={"Content-Type": "application/json"}
            ),
            timeout=5,
        ) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.load(exc)


async def run():
    url = "ws://127.0.0.1:8000/updates/"
    payload = {"token": str(uuid.uuid4()), "body": "Leave the key at reception."}
    async with connect(url, origin=origin) as a, connect(url, origin=origin) as b:
        for ws in (a, b):
            assert json.loads(await ws.recv())["event"] == "sync"
        status, note = await asyncio.to_thread(request, payload)
        assert status == 201
        for ws in (a, b):
            assert json.loads(await ws.recv()) == {"event": "refresh", "id": note["id"]}
        assert request(payload)[0] == 200
        assert request(dict(payload, body="Oops"))[0] == 409
        rows = [n for n in request()[1] if n["id"] == note["id"]]
        assert len(rows) == 1 and rows[0]["preview"] == payload["body"]
    print("PASS: two listeners, worker preview, safe retry, conflict and readback")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(run(), 20))
