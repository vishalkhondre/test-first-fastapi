"""Run with the chapter 8 project interpreter from its checkout (see project/CH01.md)."""
import asyncio
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path.cwd()))


async def verify():
    if not os.environ.get("DATABASE_URL", "").endswith("/flagpost_intro_check"):
        raise SystemExit("Use a fresh, dedicated flagpost_intro_check database.")
    from httpx2 import ASGITransport, AsyncClient
    from app.main import app
    from app.db import engine
    page = (ROOT / "content/chapters/what-we-build.md").read_text()
    create, correct, missing = re.findall(r"```http\n(.*?)\n```", page, re.S)
    bodies = [json.loads(x) for x in re.findall(r"```json\n(.*?)\n```", page, re.S)]
    assert len(bodies) == 2
    method, url = create.splitlines()[0].split()
    data = json.loads(create.split("\n\n")[1])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        for status in (201, 409):
            payload = data if status == 201 else dict(data, enabled=True)
            r = await c.request(method, url, json=payload)
            assert r.status_code == status, r.text
        for request, expected in zip((correct, missing), bodies, strict=True):
            r = await c.request(*request.split())
            assert r.status_code == 200 and r.json() == expected, r.text
            print(r.status_code, r.json())
        assert (await c.get(missing.split()[1].removesuffix("/evaluation"))).status_code == 404
        assert (await c.post(url, json={"key": "active-checkout", "enabled": True})).status_code == 201
        r = await c.get("/flags/active-checkout/evaluation")
        assert r.status_code == 200 and r.json() == dict(key="active-checkout", enabled=True, reason="flag_enabled")
    await engine.dispose()
    print("PASS creation, duplicate, disabled, missing, missing record and enabled")


if __name__ == "__main__":
    asyncio.run(verify())
