"""End-to-end smoke test of the Nationcraft API game flow."""
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from app.core.database import engine, Base, async_session
from app.models.user import User
from app.models.game import Country, World
from app.main import app


async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Idempotent cleanup of previous smoke data
    async with async_session() as s:
        res = await s.execute(select(World).where(World.name == "SmokeWorld"))
        for w in res.scalars().all():
            await s.delete(w)
        res = await s.execute(select(User).where(User.username.in_(["smoke_admin", "smoke_player"])))
        for u in res.scalars().all():
            await s.delete(u)
        await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        # Register two users
        r1 = await c.post("/api/v1/auth/register/", json={
            "username": "smoke_admin", "email": "smoke_admin@example.com",
            "password": "password123", "confirm_password": "password123", "display_name": "A"})
        assert r1.status_code == 201, r1.text
        r2 = await c.post("/api/v1/auth/register/", json={
            "username": "smoke_player", "email": "smoke_player@example.com",
            "password": "password123", "confirm_password": "password123", "display_name": "P"})
        assert r2.status_code == 201, r2.text

        # Promote admin via DB
        async with async_session() as s:
            res = await s.execute(select(User).where(User.username == "smoke_admin"))
            u = res.scalar_one()
            u.is_superuser = True
            await s.commit()

        admin_tok = (await c.post("/api/v1/auth/login/", json={"username": "smoke_admin", "password": "password123"})).json()["access"]
        player_tok = (await c.post("/api/v1/auth/login/", json={"username": "smoke_player", "password": "password123"})).json()["access"]
        ah = {"Authorization": f"Bearer {admin_tok}"}
        ph = {"Authorization": f"Bearer {player_tok}"}

        # Create world
        w = await c.post("/api/v1/worlds/", headers=ah, json={"name": "SmokeWorld", "era": "modern"})
        assert w.status_code == 201, w.text
        world_id = w.json()["id"]
        print("World created:", world_id)

        # Bulk create premade countries
        bc = await c.post(f"/api/v1/admin/worlds/{world_id}/countries/", headers=ah)
        assert bc.status_code == 200, bc.text
        print("Premade countries:", bc.json()["count"])

        # Create player country
        cc = await c.post("/api/v1/countries/", headers=ph, json={"name": "SmokeLand", "world_id": world_id})
        assert cc.status_code == 201, cc.text
        country_id = cc.json()["id"]
        print("Player country:", country_id)

        # Build infrastructure
        bi = await c.post(f"/api/v1/countries/{country_id}/infra/build/", headers=ph, json={"kind": "agriculture"})
        assert bi.status_code == 200, bi.text
        print("Build infra agriculture:", bi.json())

        # Build a standard structure
        bs = await c.post(f"/api/v1/countries/{country_id}/build/", headers=ph, json={"kind": "factory"})
        assert bs.status_code == 200, bs.text
        print("Build structure factory OK")

        # Recruit a unit
        ru = await c.post(f"/api/v1/countries/{country_id}/recruit/", headers=ph, json={"unit_type": "infantry", "quantity": 5})
        assert ru.status_code == 200, ru.text
        print("Recruit infantry OK")

        # Buy equipment
        eq = await c.post(f"/api/v1/countries/{country_id}/inventory/buy/", headers=ph, json={"equipment_id": "infantry_100"})
        assert eq.status_code == 200, eq.text
        print("Buy equipment:", eq.json()["name"])

        # War overview
        wo = await c.get(f"/api/v1/countries/{country_id}/war-overview/")
        assert wo.status_code == 200, wo.text
        print("War overview total power:", wo.json()["total_power"])

        # Province attack on an enemy province
        enemy = await c.get(f"/api/v1/countries/", params={"world_id": world_id})
        enemies = [c2 for c2 in enemy.json()["items"] if c2["id"] != country_id]
        assert enemies, "no enemies"
        enemy_id = enemies[0]["id"]
        eps = await c.get(f"/api/v1/countries/{country_id}/enemy-provinces/{enemy_id}/")
        assert eps.status_code == 200, eps.text
        if eps.json():
            prov_id = eps.json()[0]["id"]
            atk = await c.post(f"/api/v1/countries/{country_id}/province-attack/", headers=ph,
                               json={"target_province_id": prov_id, "domain": "land"})
            print("Province attack:", atk.status_code, (atk.json() if atk.status_code == 200 else atk.text)[:1] if isinstance(atk.json(), list) else atk.json().get("winner_name"))
        else:
            print("Enemy had no provinces to attack")

        # Diplomacy propose
        pr = await c.post(f"/api/v1/countries/{country_id}/diplomacy/propose/", headers=ph,
                          json={"target_country_id": enemy_id, "relation_type": "peace"})
        assert pr.status_code == 200, pr.text
        print("Diplomacy propose OK")

        # Market create + buy
        mo = await c.post(f"/api/v1/countries/{country_id}/market/create/", headers=ph,
                          json={"resource_type": "energy", "quantity": 10, "price_per_unit": 5.0})
        assert mo.status_code == 201, mo.text
        offer_id = mo.json()["id"]
        print("Market offer created:", offer_id)
        offs = await c.get("/api/v1/offers/")
        assert offs.status_code == 200, offs.text
        print("Offers listed:", len(offs.json()))

        # Advance the world
        adv = await c.post(f"/api/v1/worlds/{world_id}/advance/", headers=ah)
        assert adv.status_code == 200, adv.text
        print("World advanced to turn:", adv.json()["new_turn"])

        # Victory status
        vs = await c.get(f"/api/v1/worlds/{world_id}/victory/")
        print("Victory status:", vs.json())

        # Collect offline income
        ci = await c.post(f"/api/v1/countries/{country_id}/collect-income/", headers=ph)
        assert ci.status_code == 200, ci.text
        print("Collect income OK, treasury after:", ci.json().get("treasury_after"))

        print("\nSMOKE TEST PASSED")


if __name__ == "__main__":
    asyncio.run(main())
