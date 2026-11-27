import asyncio
import aiosqlite
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.config import settings
from app.db.database import init_db
from app.db.seed import seed_if_empty

async def main():
    print("Testing server startup, lifespan and endpoints...")
    # Initialize DB and seed as lifespan would
    await init_db()
    async with aiosqlite.connect(settings.DATABASE_URL) as db:
        db.row_factory = aiosqlite.Row
        await seed_if_empty(db)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Test root endpoint
        r = await client.get("/")
        print(f"GET / -> {r.status_code}: {r.json()}")
        assert r.status_code == 200
        assert r.json()["status"] == "running"

        # Test incidents list
        r = await client.get("/api/incidents/")
        print(f"GET /api/incidents/ -> {r.status_code}, count: {len(r.json())}")
        assert r.status_code == 200
        assert len(r.json()) > 0

        # Test health summary
        r = await client.get("/api/metrics/health")
        print(f"GET /api/metrics/health -> {r.status_code}: {r.json().get('total_incidents')} total incidents")
        assert r.status_code == 200

        # Test runbooks list
        r = await client.get("/api/runbooks/")
        print(f"GET /api/runbooks/ -> {r.status_code}, count: {len(r.json())}")
        assert r.status_code == 200

        # Test incident diagnose endpoint on first incident
        incidents = r.json()
        inc_id = (await client.get("/api/incidents/")).json()[0]["id"]
        r = await client.post(f"/api/incidents/{inc_id}/diagnose")
        print(f"POST /api/incidents/{inc_id}/diagnose -> {r.status_code}")
        assert r.status_code == 200
        diag = r.json()
        print(f"Diagnosis returned: {diag.get('diagnosis')[:80]}...")

        # Test incident remediation
        r = await client.post(f"/api/incidents/{inc_id}/remediate", json={"action": "Restart container"})
        print(f"POST /api/incidents/{inc_id}/remediate -> {r.status_code}: {r.json().get('status')}")
        assert r.status_code == 200

    print("\nALL SERVER ENDPOINT TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(main())
