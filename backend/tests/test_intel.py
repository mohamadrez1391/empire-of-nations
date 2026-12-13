"""Fog-of-war tests: foreign internals are masked or forbidden server-side."""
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
async def intel_world(client, admin_user):
    """One world, two player countries with stocked invaders."""
    w = (await client.post("/api/v1/worlds/", headers=auth_header(admin_user["token"]),
                           json={"name": "Intel World", "era": "modern"})).json()
    ta = await make_user(client, "intel_att")
    tb = await make_user(client, "intel_def")
    ca = (await client.post("/api/v1/countries/", headers=auth_header(ta),
                            json={"name": "IntelA", "world_id": w["id"]})).json()
    cb = (await client.post("/api/v1/countries/", headers=auth_header(tb),
                            json={"name": "IntelB", "world_id": w["id"]})).json()
    for _ in range(3):
        await client.post(f"/api/v1/countries/{ca['id']}/inventory/buy/",
                          headers=auth_header(ta), json={"equipment_id": "infantry_100"})
    return {"w": w, "ta": ta, "tb": tb, "ca": ca, "cb": cb,
            "admin": admin_user["token"]}


@pytest.mark.asyncio
async def test_owner_sees_full_detail(client, intel_world):
    w = intel_world
    r = await client.get(f"/api/v1/countries/{w['ca']['id']}/",
                         headers=auth_header(w["ta"]))
    assert r.status_code == 200
    body = r.json()
    assert body["visible"] is True
    assert body["treasury"] is not None and body["treasury"] > 0
    assert body["military_power"] is not None
    assert body["power_band"] in ("Weak", "Modest", "Strong", "Superpower")


@pytest.mark.asyncio
async def test_foreign_detail_masked(client, intel_world):
    w = intel_world
    r = await client.get(f"/api/v1/countries/{w['cb']['id']}/",
                         headers=auth_header(w["ta"]))
    assert r.status_code == 200
    body = r.json()
    assert body["visible"] is False
    # exact internals hidden
    assert body["treasury"] is None
    assert body["manpower"] is None
    assert body["tax_rate"] is None
    assert body["war_exhaustion"] is None
    assert body["military_power"] is None
    # public headlines intact, band is a real function of true strength
    assert body["name"] == "IntelB"
    assert body["gdp"] is not None
    assert body["power_band"] in ("Weak", "Modest", "Strong", "Superpower")


@pytest.mark.asyncio
async def test_anonymous_detail_masked(client, intel_world):
    w = intel_world
    r = await client.get(f"/api/v1/countries/{w['ca']['id']}/")
    assert r.status_code == 200
    assert r.json()["visible"] is False
    assert r.json()["treasury"] is None


@pytest.mark.asyncio
async def test_admin_sees_full_detail(client, intel_world):
    w = intel_world
    r = await client.get(f"/api/v1/countries/{w['cb']['id']}/",
                         headers=auth_header(w["admin"]))
    assert r.status_code == 200
    assert r.json()["visible"] is True
    assert r.json()["treasury"] is not None


@pytest.mark.asyncio
async def test_list_masks_foreign_but_not_own(client, intel_world):
    w = intel_world
    r = await client.get(f"/api/v1/countries/?world_id={w['w']['id']}",
                         headers=auth_header(w["ta"]))
    assert r.status_code == 200
    items = {c["name"]: c for c in r.json()["items"]}
    assert items["IntelA"]["visible"] is True
    assert items["IntelA"]["treasury"] is not None
    assert items["IntelB"]["visible"] is False
    assert items["IntelB"]["treasury"] is None
    assert items["IntelB"]["power_band"] is not None


INTERNALS = [
    "buildings", "units", "research", "forces", "movements",
    "unrest", "inventory", "infra", "summary",
]


@pytest.mark.asyncio
async def test_foreign_internals_forbidden(client, intel_world):
    w = intel_world
    for ep in INTERNALS:
        r = await client.get(f"/api/v1/countries/{w['cb']['id']}/{ep}/",
                             headers=auth_header(w["ta"]))
        assert r.status_code == 403, f"{ep}: {r.status_code}"


@pytest.mark.asyncio
async def test_anonymous_internals_unauthorized(client, intel_world):
    w = intel_world
    for ep in INTERNALS:
        r = await client.get(f"/api/v1/countries/{w['ca']['id']}/{ep}/")
        assert r.status_code == 401, f"{ep}: {r.status_code}"


@pytest.mark.asyncio
async def test_owner_internals_allowed(client, intel_world):
    w = intel_world
    for ep in INTERNALS:
        r = await client.get(f"/api/v1/countries/{w['ca']['id']}/{ep}/",
                             headers=auth_header(w["ta"]))
        assert r.status_code == 200, f"{ep}: {r.status_code} {r.text[:100]}"


@pytest.mark.asyncio
async def test_province_defense_masked_for_foreign(client, intel_world):
    w = intel_world
    own = await client.get(f"/api/v1/countries/{w['ca']['id']}/provinces/",
                           headers=auth_header(w["ta"]))
    assert own.status_code == 200
    assert all(p["defense_level"] is not None for p in own.json())
    foreign = await client.get(f"/api/v1/countries/{w['ca']['id']}/provinces/",
                               headers=auth_header(w["tb"]))
    assert foreign.status_code == 200
    assert all(p["defense_level"] is None for p in foreign.json())
    # geography stays observable
    assert foreign.json()[0]["terrain"] is not None
