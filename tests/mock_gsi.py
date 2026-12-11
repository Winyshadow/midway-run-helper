"""Fake Dota feed for testing live mode without the game.

Serves app/index.html on http://localhost:3011/ and a made-up /state
(Hoodwink with a few Force Boots parts and 2,350 gold), just like server.ps1 does with real data.

Run:  python tests/mock_gsi.py      then open http://localhost:3011/
"""
import http.server
import json
import time
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "app" / "index.html"
STATE = {
    "provider": {"name": "Dota 2", "timestamp": 0},
    "hero": {"name": "npc_dota_hero_hoodwink"},
    "player": {"gold": 2350},
    "items": {
        "slot0": {"name": "item_boots"}, "slot1": {"name": "item_staff_of_wizardry"},
        "slot2": {"name": "item_fluffy_hat"}, "slot3": {"name": "item_void_stone"},
        "slot4": {"name": "empty"}, "stash0": {"name": "item_mystery_carnival_thing"},
        "teleport0": {"name": "item_tpscroll"},
    },
    "auth": {"token": "x"},
}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/state"):
            STATE["provider"]["timestamp"] = int(time.time())
            body, ctype = json.dumps(STATE).encode(), "application/json"
        else:
            body, ctype = PAGE.read_bytes(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 3011), Handler).serve_forever()
