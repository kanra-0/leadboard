"""Prospect Explorer — interactive UI for browsing the prospects database."""

import json
import os
from pathlib import Path
from aiohttp import web

PROSPECTS_PATH = Path(os.getenv("PROSPECTS_PATH", "/opt/neatlogs/data/prospects.json"))
PORT = int(os.getenv("EXPLORER_PORT", "3003"))
STATIC_DIR = Path(__file__).parent / "static"


async def handle_api_prospects(request: web.Request) -> web.Response:
    """Return all prospects as JSON."""
    if not PROSPECTS_PATH.exists():
        return web.json_response({"prospects": [], "total": 0})

    data = json.loads(PROSPECTS_PATH.read_text(encoding="utf-8"))

    # Convert to list format for the frontend
    prospects = []
    for key, entry in data.items():
        entry["_key"] = key
        prospects.append(entry)

    # Sort by score descending
    prospects.sort(key=lambda x: x.get("score", x.get("icp_score", 0)), reverse=True)

    return web.json_response({"prospects": prospects, "total": len(prospects)})


async def handle_api_stats(request: web.Request) -> web.Response:
    """Return aggregate stats."""
    if not PROSPECTS_PATH.exists():
        return web.json_response({})

    data = json.loads(PROSPECTS_PATH.read_text(encoding="utf-8"))

    total = len(data)
    tier_a = sum(1 for v in data.values() if v.get("tier") == "A")
    tier_b = sum(1 for v in data.values() if v.get("tier") == "B")
    with_linkedin = sum(1 for v in data.values() if v.get("linkedin_url"))
    with_twitter = sum(1 for v in data.values() if v.get("twitter"))
    with_both = sum(1 for v in data.values() if v.get("linkedin_url") and v.get("twitter"))

    sources = {}
    for v in data.values():
        for s in v.get("sources", []):
            sources[s] = sources.get(s, 0) + 1

    return web.json_response({
        "total": total,
        "tier_a": tier_a,
        "tier_b": tier_b,
        "with_linkedin": with_linkedin,
        "with_twitter": with_twitter,
        "with_both": with_both,
        "by_source": sources,
    })


async def handle_index(request: web.Request) -> web.Response:
    """Serve the main HTML page."""
    index_path = STATIC_DIR / "index.html"
    return web.FileResponse(index_path)


app = web.Application()
app.router.add_get("/", handle_index)
app.router.add_get("/api/prospects", handle_api_prospects)
app.router.add_get("/api/stats", handle_api_stats)
app.router.add_static("/static", STATIC_DIR)

if __name__ == "__main__":
    print(f"Prospect Explorer starting on 127.0.0.1:{PORT}")
    web.run_app(app, host="127.0.0.1", port=PORT, print=None)
