"""Tests for game endpoints (worlds, countries, buildings, etc.)."""
import pytest
from tests.conftest import auth_header


@pytest.mark.asyncio
async def test_create_world(client, admin_user):
    resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Test World", "era": "modern"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test World"


@pytest.mark.asyncio
async def test_create_world_forbidden_for_non_admin(client, test_user):
    resp = await client.post("/api/v1/worlds/", headers=auth_header(test_user["token"]),
        json={"name": "Hacker World", "era": "modern"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_worlds(client, admin_user):
    await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "World 1", "era": "modern"})
    resp = await client.get("/api/v1/worlds/")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_world_search(client, admin_user):
    await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "UniqueWorldName", "era": "modern"})
    resp = await client.get("/api/v1/worlds/?search=UniqueWorld")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.asyncio
async def test_create_country(client, test_user, admin_user):
    world_resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Country World", "era": "modern"})
    world_id = world_resp.json()["id"]
    resp = await client.post("/api/v1/countries/", headers=auth_header(test_user["token"]),
        json={"name": "Test Country", "world_id": world_id})
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Country"


@pytest.mark.asyncio
async def test_build(client, test_user, admin_user):
    world_resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Build World", "era": "modern"})
    world_id = world_resp.json()["id"]
    country_resp = await client.post("/api/v1/countries/", headers=auth_header(test_user["token"]),
        json={"name": "Build Country", "world_id": world_id})
    country_id = country_resp.json()["id"]
    resp = await client.post(f"/api/v1/countries/{country_id}/build/",
        headers=auth_header(test_user["token"]), json={"kind": "factory"})
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


@pytest.mark.asyncio
async def test_recruit(client, test_user, admin_user):
    world_resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Recruit World", "era": "modern"})
    world_id = world_resp.json()["id"]
    country_resp = await client.post("/api/v1/countries/", headers=auth_header(test_user["token"]),
        json={"name": "Recruit Country", "world_id": world_id})
    country_id = country_resp.json()["id"]
    resp = await client.post(f"/api/v1/countries/{country_id}/recruit/",
        headers=auth_header(test_user["token"]), json={"unit_type": "infantry", "quantity": 5})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_unrest(client, test_user, admin_user):
    world_resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Unrest World", "era": "modern"})
    world_id = world_resp.json()["id"]
    country_resp = await client.post("/api/v1/countries/", headers=auth_header(test_user["token"]),
        json={"name": "Unrest Country", "world_id": world_id})
    country_id = country_resp.json()["id"]
    resp = await client.get(f"/api/v1/countries/{country_id}/unrest/",
        headers=auth_header(test_user["token"]))
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_battle_mutations_require_participant(client, test_user, admin_user):
    # Setup: world + attacker (test_user) and defender (second player)
    # Note: one country per user per world is enforced by the API.
    world_resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
        json={"name": "Battle World", "era": "modern"})
    world_id = world_resp.json()["id"]
    c1 = (await client.post("/api/v1/countries/", headers=auth_header(test_user["token"]),
        json={"name": "Attacker", "world_id": world_id})).json()
    await client.post("/api/v1/auth/register/", json={
        "username": "defender", "email": "defender@example.com",
        "password": "defender123", "confirm_password": "defender123"})
    defender_tok = (await client.post("/api/v1/auth/login/", json={
        "username": "defender", "password": "defender123"})).json()["access"]
    c2 = (await client.post("/api/v1/countries/", headers=auth_header(defender_tok),
        json={"name": "Defender", "world_id": world_id})).json()
    battle = (await client.post("/api/v1/battles/", headers=auth_header(test_user["token"]),
        json={"attacker_country_id": c1["id"], "defender_country_id": c2["id"]})).json()
    bid = battle["id"]

    # Outsider user with their own country (not a participant)
    await client.post("/api/v1/auth/register/", json={
        "username": "outsider", "email": "outsider@example.com",
        "password": "outsider123", "confirm_password": "outsider123"})
    outsider_tok = (await client.post("/api/v1/auth/login/", json={
        "username": "outsider", "password": "outsider123"})).json()["access"]
    oc = (await client.post("/api/v1/countries/", headers=auth_header(outsider_tok),
        json={"name": "OutsiderLand", "world_id": world_id})).json()

    deploy_body = {"country_id": oc["id"], "equipment_id": "infantry_100",
                   "domain": "land", "quantity": 1}

    # No token -> 401
    resp = await client.post(f"/api/v1/battles/{bid}/deploy", json=deploy_body)
    assert resp.status_code == 401
    # Outsider acting with own (non-participant) country -> 403
    resp = await client.post(f"/api/v1/battles/{bid}/deploy",
        headers=auth_header(outsider_tok), json=deploy_body)
    assert resp.status_code == 403
    # Outsider trying to decide tactics for someone else's country -> 403
    resp = await client.post(f"/api/v1/battles/{bid}/command",
        headers=auth_header(outsider_tok),
        json={"country_id": c1["id"], "domain": "land", "command": "attack"})
    assert resp.status_code == 403
    # Outsider advancing someone else's battle -> 403
    resp = await client.post(f"/api/v1/battles/{bid}/advance/",
        headers=auth_header(outsider_tok))
    assert resp.status_code == 403
    # Anonymous advance -> 401
    resp = await client.post(f"/api/v1/battles/{bid}/advance/")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_pagination(client, admin_user):
    for i in range(5):
        await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
            json={"name": f"Page World {i}", "era": "modern"})
    resp = await client.get("/api/v1/worlds/?skip=0&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 2
    assert data["total"] >= 5
