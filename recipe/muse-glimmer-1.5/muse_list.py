"""Small vLLM middleware for the agents preset. Every other route, streamed answers included, passes through untouched.

GET /v1/models lists only the model with the adapter and gives it the context window that vLLM leaves empty
for adapters. Otherwise a client that takes the first model would lose Pi-Agent v4.
GET /health answers {"status": "ok"} like llama.cpp.
"""
import json


class MuseList:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "").rstrip("/")
        if scope["type"] != "http" or scope.get("method") != "GET" or path not in ("/v1/models", "/health"):
            return await self.app(scope, receive, send)
        start, body = {}, b""

        async def keep(message):
            nonlocal start, body
            if message["type"] == "http.response.start":
                start = message
            elif message["type"] == "http.response.body":
                body += message.get("body", b"")

        await self.app(scope, receive, keep)
        status = start.get("status", 500)
        if status == 200 and path == "/health":
            body = b'{"status":"ok"}'
        elif status == 200:
            listing = json.loads(body)
            window = next((m["max_model_len"] for m in listing["data"] if m.get("max_model_len")), None)
            adapters = [m for m in listing["data"] if m.get("parent")]
            for model in adapters:
                model["max_model_len"] = model.get("max_model_len") or window
            listing["data"] = adapters or listing["data"]
            body = json.dumps(listing, separators=(",", ":")).encode()
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json"),
                                (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
