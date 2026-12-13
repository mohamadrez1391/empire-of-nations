"""Province graph, routed movement, and the world map-data adapter."""
import pytest
from tests.conftest import auth_header


async def make_user(client, username):
    await client.post("/api/v1/auth/register/", json={
        "username": username, "email": f"{username}@example.com",
        "password": "password123", "confirm_password": "password123"})
    login = await client.post("/api/v1/auth/login/",
                              json={"username": username, "password": "password123"})
    return login.json()["access"]


@pytest.fixture
async def map_world(client, admin_user):
    w = (await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
                           json={"name": "Graph World", "era": "modern"})).json()
    ta = await make_user(client, "graph_att")
    ca = (await client.post("/api/v1/countries/", headers=auth_header(ta),
                            json={"name": "GraphA", "world_id": w["id"]})).json()
    return {"w": w, "ta": ta, "ca": ca, "admin": admin_user["token"]}


async def provinces_of(client, token, country_id):
    r = await client.get(f"/api/v1/countries/{country_id}/provinces/",
                         headers=auth_header(token))
    assert r.status_code == 200
    return {p["name"].split("_")[-1]: p for p in r.json()}


async def garrison(client, token, country_id, province_id, unit_type="infantry", qty=10):
    # recruit then deploy to station forces
    r = await client.post(f"/api/v1/countries/{country_id}/recruit/",
                          headers=auth_header(token),
                          json={"unit_type": unit_type, "quantity": qty})
    assert r.status_code == 200, r.text
    r = await client.post(f"/api/v1/countries/{country_id}/deploy/?province_id={province_id}"
                          f"&unit_type={unit_type}&quantity={qty}",
                          headers=auth_header(token))
    assert r.status_code == 200, r.text


@pytest.mark.asyncio
async def test_graph_built_and_chained(client, map_world, admin_user):
    w = map_world
    r = await client.get(f"/api/v1/worlds/{w['w']['id']}/map/",
                         headers=auth_header(w["ta"]))
    assert r.status_code == 200
    body = r.json()
    assert body["turn"] >= 0
    assert len(body["provinces"]) == 5
    by_name = {p["name"].split("_")[-1]: p for p in body["provinces"]}
    # chain links from the canonical grid
    assert by_name["north"]["id"] in by_name["capital"]["neighbors"]
    assert by_name["south"]["id"] in by_name["north"]["neighbors"]
    assert all("terrain" in p and p["terrain"] for p in body["provinces"])
    # owner sees exact defense
    assert all(p["defense_level"] is not None for p in body["provinces"])


@pytest.mark.asyncio
async def test_map_endpoint_masks_foreign(client, map_world):
    w = map_world
    tb = await make_user(client, "graph_outsider")
    r = await client.get(f"/api/v1/worlds/{w['w']['id']}/map/", headers=auth_header(tb))
    assert r.status_code == 200
    body = r.json()
    assert all(p["defense_level"] is None for p in body["provinces"])
    assert all(p["forces"] == [] for p in body["provinces"])
    assert body["movements"] == []
    assert body["supply_routes"] == []
    # geography stays observable
    assert all(p["neighbors"] for p in body["provinces"])


@pytest.mark.asyncio
async def test_movement_routed_multihop(client, map_world):
    w = map_world
    provs = await provinces_of(client, w["ta"], w["ca"]["id"])
    await garrison(client, w["ta"], w["ca"]["id"], provs["capital"]["id"], qty=10)
    src, dst = provs["capital"]["id"], provs["west"]["id"]
    r = await client.post(f"/api/v1/countries/{w['ca']['id']}/movement/create/",
                          headers=auth_header(w["ta"]),
                          json={"from_province_id": src, "to_province_id": dst,
                                "unit_type": "infantry", "quantity": 6})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["path"][0] == src and body["path"][-1] == dst
    assert body["eta_turn"] == len(body["path"]) - 1
    assert body["eta_turn"] >= 1
    # hop-by-hop: one world turn advances exactly one hop
    await client.post(f"/api/v1/worlds/{w['w']['id']}/advance/",
                      headers=auth_header(w["admin"]))
    movs = await client.get(f"/api/v1/countries/{w['ca']['id']}/movements/",
                            headers=auth_header(w["ta"]))
    m = [x for x in movs.json() if x["status"] == "in_transit"]
    assert m, "movement should still be in transit after one hop of a multi-hop route"


@pytest.mark.asyncio
async def test_movement_arrives_and_transfers(client, map_world):
    w = map_world
    provs = await provinces_of(client, w["ta"], w["ca"]["id"])
    await garrison(client, w["ta"], w["ca"]["id"], provs["north"]["id"], qty=8)
    src, dst = provs["north"]["id"], provs["south"]["id"]  # adjacent: 1 hop
    r = await client.post(f"/api/v1/countries/{w['ca']['id']}/movement/create/",
                          headers=auth_header(w["ta"]),
                          json={"from_province_id": src, "to_province_id": dst,
                                "unit_type": "infantry", "quantity": 5})
    assert r.status_code == 200, r.text
    assert r.json()["eta_turn"] == 1
    await client.post(f"/api/v1/worlds/{w['w']['id']}/advance/",
                      headers=auth_header(w["admin"]))
    forces = await client.get(f"/api/v1/countries/{w['ca']['id']}/forces/",
                              headers=auth_header(w["ta"]))
    at_dest = [f for f in forces.json()
               if f["province_id"] == dst and f["unit_type"] == "infantry"]
    assert at_dest and at_dest[0]["quantity"] >= 5


@pytest.mark.asyncio
async def test_movement_blocked_by_enemy(client, map_world):
    from tests.conftest import TestSessionLocal
    from app.models.game import Province as ProvinceModel
    w = map_world
    provs = await provinces_of(client, w["ta"], w["ca"]["id"])
    # enemy seizes the middle of the chain: north + south go hostile
    tb = await make_user(client, "graph_enemy")
    cb = (await client.post("/api/v1/countries/", headers=auth_header(tb),
                            json={"name": "GraphB", "world_id": w["w"]["id"]})).json()
    async with TestSessionLocal() as s:
        for key in ("north", "south"):
            p = await s.get(ProvinceModel, provs[key]["id"])
            p.owner_id = cb["id"]
        await s.commit()
    await garrison(client, w["ta"], w["ca"]["id"], provs["capital"]["id"], qty=10)
    # capital is now cut off from east/west by hostile ground
    r = await client.post(f"/api/v1/countries/{w['ca']['id']}/movement/create/",
                          headers=auth_header(w["ta"]),
                          json={"from_province_id": provs["capital"]["id"],
                                "to_province_id": provs["east"]["id"],
                                "unit_type": "infantry", "quantity": 4})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_movement_no_teleport_same_province(client, map_world):
    w = map_world
    provs = await provinces_of(client, w["ta"], w["ca"]["id"])
    await garrison(client, w["ta"], w["ca"]["id"], provs["capital"]["id"], qty=10)
    src = provs["capital"]["id"]
    r = await client.post(f"/api/v1/countries/{w['ca']['id']}/movement/create/",
                          headers=auth_header(w["ta"]),
                          json={"from_province_id": src, "to_province_id": src,
                                "unit_type": "infantry", "quantity": 4})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_map_battles_and_supply_routes(client, map_world):
    w = map_world
    provs = await provinces_of(client, w["ta"], w["ca"]["id"])
    await garrison(client, w["ta"], w["ca"]["id"], provs["north"]["id"], qty=6)
    # battle over a province shows up with front state
    tb = await make_user(client, "graph_foe")
    cb = (await client.post("/api/v1/countries/", headers=auth_header(tb),
                            json={"name": "GraphFoe", "world_id": w["w"]["id"]})).json()
    foe_provs = await client.get(f"/api/v1/countries/{cb['id']}/provinces/",
                                 headers=auth_header(tb))
    foe_target = foe_provs.json()[0]["id"]
    b = await client.post("/api/v1/battles/", headers=auth_header(w["ta"]), json={
        "attacker_country_id": w["ca"]["id"], "defender_country_id": cb["id"],
        "province_id": foe_target})
    # defender has no units; give attacker minimal deployment not needed for listing
    assert b.status_code == 200, b.text
    r = await client.get(f"/api/v1/worlds/{w['w']['id']}/map/", headers=auth_header(w["ta"]))
    body = r.json()
    assert any(x["id"] == b.json()["id"] and x["province_id"] == foe_target
               for x in body["battles"])
    assert "ground" in body["battles"][0]["fronts"]
    routes = body["supply_routes"]
    assert any(x["to_province_id"] == provs["north"]["id"] for x in routes)
