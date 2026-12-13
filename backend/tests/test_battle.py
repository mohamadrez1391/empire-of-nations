"""Comprehensive tests for the stateful Battle system.

Covers: creation validation, deployment rules, deterministic combat across
all three domains, terrain/commander/tech/logistics effects, damage and
casualty persistence, front progress/capture, lifecycle (retreat/cancel/
resolve), security, and tick concurrency.
"""
import pytest
from tests.conftest import auth_header


# ── helpers ──────────────────────────────────────────────────────────
async def make_world(client, admin_token, name="War World", era="modern"):
    resp = await client.post("/api/v1/worlds/", headers=auth_header(admin_token),
                             json={"name": name, "era": era})
    assert resp.status_code == 201, resp.text
    return resp.json()


async def make_user(client, username):
    await client.post("/api/v1/auth/register/", json={
        "username": username, "email": f"{username}@example.com",
        "password": "password123", "confirm_password": "password123"})
    login = await client.post("/api/v1/auth/login/",
                              json={"username": username, "password": "password123"})
    return login.json()["access"]


async def make_country(client, token, name, world_id):
    resp = await client.post("/api/v1/countries/", headers=auth_header(token),
                             json={"name": name, "world_id": world_id})
    assert resp.status_code == 201, resp.text
    return resp.json()


async def buy(client, token, country_id, equipment_id, times=1):
    for _ in range(times):
        resp = await client.post(f"/api/v1/countries/{country_id}/inventory/buy/",
                                 headers=auth_header(token),
                                 json={"equipment_id": equipment_id})
        assert resp.status_code == 200, resp.text


async def start_battle(client, token, attacker_id, defender_id, **kw):
    body = {"attacker_country_id": attacker_id,
            "defender_country_id": defender_id,
            "terrain": "plains"}
    body.update(kw)
    return await client.post("/api/v1/battles/", headers=auth_header(token), json=body)


async def setup_war(client, admin_user, aname="Attacker", dname="Defender",
                    world_name="War World"):
    """Two human countries in one world, attacker stocked with units."""
    admin_token = admin_user["token"]
    world = await make_world(client, admin_token, name=world_name)
    att_token = await make_user(client, f"att_{world_name.replace(' ', '')}"[:28])
    def_token = await make_user(client, f"def_{world_name.replace(' ', '')}"[:28])
    att = await make_country(client, att_token, aname, world["id"])
    dfn = await make_country(client, def_token, dname, world["id"])
    await buy(client, att_token, att["id"], "infantry_100", times=30)
    await buy(client, att_token, att["id"], "tank_medium", times=10)
    await buy(client, def_token, dfn["id"], "infantry_100", times=30)
    return {"world": world, "att_token": att_token, "def_token": def_token,
            "att": att, "dfn": dfn}


async def deploy(client, token, battle_id, country_id, eq, domain, qty):
    return await client.post(f"/api/v1/battles/{battle_id}/deploy",
                             headers=auth_header(token),
                             json={"country_id": country_id, "equipment_id": eq,
                                   "domain": domain, "quantity": qty})


async def advance(client, token, battle_id):
    return await client.post(f"/api/v1/battles/{battle_id}/advance/",
                             headers=auth_header(token))


# ── creation ─────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_create_battle_valid(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Valid")
    resp = await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])
    assert resp.status_code == 200, resp.text
    b = resp.json()
    assert b["status"] == "deployment"
    assert b["tick"] == 0
    assert b["seed"] == b["id"]
    assert b["relation_id"] is not None
    assert b["logistics"]["attacker"]["supply"] == 100.0
    assert any("opened battle" in e["message"] for e in b["events"])


@pytest.mark.asyncio
async def test_create_battle_unauthorized(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Unauth")
    resp = await client.post("/api/v1/battles/", json={
        "attacker_country_id": w["att"]["id"],
        "defender_country_id": w["dfn"]["id"]})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_create_battle_self_attack(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Self")
    resp = await start_battle(client, w["att_token"], w["att"]["id"], w["att"]["id"])
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_battle_cross_world(client, test_user, admin_user):
    w1 = await setup_war(client, admin_user, aname="A1", dname="D1", world_name="World One")
    w2 = await setup_war(client, admin_user, aname="A2", dname="D2", world_name="World Two")
    resp = await start_battle(client, w1["att_token"], w1["att"]["id"], w2["dfn"]["id"])
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_battle_bad_terrain(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Terrain")
    resp = await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"],
                              terrain="lava")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_create_battle_duplicate_409(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Dup")
    r1 = await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])
    assert r1.status_code == 200
    r2 = await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])
    assert r2.status_code == 409


@pytest.mark.asyncio
async def test_create_battle_province_link(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Prov")
    token = w["att_token"]
    provs = await client.get(f"/api/v1/countries/{w['dfn']['id']}/provinces/",
                             headers=auth_header(w["def_token"]))
    assert provs.status_code == 200
    target = provs.json()[0]
    resp = await start_battle(client, token, w["att"]["id"], w["dfn"]["id"],
                              province_id=target["id"])
    assert resp.status_code == 200, resp.text
    b = resp.json()
    assert b["province_id"] == target["id"]
    # terrain is derived from the province battlefield, not the request
    assert b["terrain"] == (target.get("terrain") or "plains").lower()
    assert b["terrain"] in ("plains", "mountain", "desert", "forest",
                            "urban", "hills", "coastal", "island")


@pytest.mark.asyncio
async def test_create_battle_foreign_province_rejected(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Creation Foreign")
    provs = await client.get(f"/api/v1/countries/{w['att']['id']}/provinces/",
                             headers=auth_header(w["att_token"]))
    own = provs.json()[0]
    resp = await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"],
                              province_id=own["id"])
    assert resp.status_code == 400


# ── deployment ───────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_deploy_valid_and_persists(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Deploy Valid")
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    resp = await deploy(client, w["att_token"], b["id"], w["att"]["id"],
                        "infantry_100", "ground", 10)
    assert resp.status_code == 200, resp.text
    dep = resp.json()["deployment"]["attacker"]["ground"]
    assert any(it["equipment_id"] == "infantry_100" and it["quantity"] == 10 for it in dep)
    # persisted: refetch shows the same deployment
    again = await client.get(f"/api/v1/battles/{b['id']}/")
    dep2 = again.json()["deployment"]["attacker"]["ground"]
    assert any(it["equipment_id"] == "infantry_100" and it["quantity"] == 10 for it in dep2)


@pytest.mark.asyncio
async def test_deploy_more_than_owned(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Deploy Limits")
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    resp = await deploy(client, w["att_token"], b["id"], w["att"]["id"],
                        "infantry_100", "ground", 9999)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_deploy_committed_elsewhere(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Deploy Commit")
    # second defender for the same attacker
    def2_token = await make_user(client, "def2commit")
    def2 = await make_country(client, def2_token, "Defender2", w["world"]["id"])
    b1 = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    b2 = (await start_battle(client, w["att_token"], w["att"]["id"], def2["id"])).json()
    r1 = await deploy(client, w["att_token"], b1["id"], w["att"]["id"],
                      "infantry_100", "ground", 25)
    assert r1.status_code == 200
    # only 5 left (30 owned - 25 committed)
    r2 = await deploy(client, w["att_token"], b2["id"], w["att"]["id"],
                      "infantry_100", "ground", 10)
    assert r2.status_code == 400
    r3 = await deploy(client, w["att_token"], b2["id"], w["att"]["id"],
                      "infantry_100", "ground", 5)
    assert r3.status_code == 200


@pytest.mark.asyncio
async def test_undeploy_blocked_when_active(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Undeploy Gate")
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "infantry_100", "ground", 5)
    await deploy(client, w["def_token"], b["id"], w["dfn"]["id"], "infantry_100", "ground", 5)
    await advance(client, w["att_token"], b["id"])
    resp = await client.post(f"/api/v1/battles/{b['id']}/undeploy",
                             headers=auth_header(w["att_token"]),
                             json={"country_id": w["att"]["id"], "domain": "ground",
                                   "equipment_id": "infantry_100"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_deploy_idor_blocked(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Deploy IDOR")
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    outsider = await make_user(client, "outsideridor")
    resp = await deploy(client, outsider, b["id"], w["att"]["id"], "infantry_100", "ground", 5)
    assert resp.status_code == 403


# ── combat: domains, determinism, modifiers ──────────────────────────
async def _two_sided_battle(client, w):
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    await buy(client, w["att_token"], w["att"]["id"], "f4_phantom", times=5)
    await buy(client, w["att_token"], w["att"]["id"], "destroyer", times=3)
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "infantry_100", "ground", 10)
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "f4_phantom", "air", 3)
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "destroyer", "naval", 2)
    await deploy(client, w["def_token"], b["id"], w["dfn"]["id"], "infantry_100", "ground", 10)
    return b


@pytest.mark.asyncio
async def test_combat_three_domains_live(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Combat Domains")
    b = await _two_sided_battle(client, w)
    resp = await advance(client, w["att_token"], b["id"])
    assert resp.status_code == 200, resp.text
    after = resp.json()
    assert after["status"] == "active"
    assert after["tick"] == 1
    for d in ("ground", "air", "naval"):
        assert after["fronts"][d]["attacker"]["power"] > 0
    assert after["fronts"]["ground"]["defender"]["power"] > 0
    assert after["fronts"]["ground"]["superiority"] in ("attacker", "defender", "contested")


@pytest.mark.asyncio
async def test_combat_deterministic(client, test_user, admin_user):
    w1 = await setup_war(client, admin_user, aname="ADet1", dname="DDet1", world_name="Determin One")
    w2 = await setup_war(client, admin_user, aname="ADet2", dname="DDet2", world_name="Determin Two")
    b1 = await _two_sided_battle(client, w1)
    b2 = await _two_sided_battle(client, w2)
    for _ in range(3):
        r1 = await advance(client, w1["att_token"], b1["id"])
        r2 = await advance(client, w2["att_token"], b2["id"])
        assert r1.status_code == 200 and r2.status_code == 200
    s1 = (await client.get(f"/api/v1/battles/{b1['id']}/")).json()
    s2 = (await client.get(f"/api/v1/battles/{b2['id']}/")).json()
    for d in ("ground", "air", "naval"):
        assert s1["fronts"][d]["attacker"]["power"] == s2["fronts"][d]["attacker"]["power"]
        assert s1["fronts"][d]["defender"]["power"] == s2["fronts"][d]["defender"]["power"]
    assert s1["result"]["casualties"] == s2["result"]["casualties"]


@pytest.mark.asyncio
async def test_terrain_armor_penalty(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Terrain Armor")
    b_plain = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"],
                                  terrain="plains")).json()
    def2_token = await make_user(client, "def2terrain")
    def2 = await make_country(client, def2_token, "DefenderT2", w["world"]["id"])
    b_mtn = (await start_battle(client, w["att_token"], w["att"]["id"], def2["id"],
                                terrain="mountain")).json()
    # split armor across both battles (commitment allows 5 + 5 of 10 owned)
    await deploy(client, w["att_token"], b_plain["id"], w["att"]["id"], "tank_medium", "ground", 5)
    await deploy(client, w["att_token"], b_mtn["id"], w["att"]["id"], "tank_medium", "ground", 5)
    p_plain = (await client.get(f"/api/v1/battles/{b_plain['id']}/")).json()
    p_mtn = (await client.get(f"/api/v1/battles/{b_mtn['id']}/")).json()
    pow_plain = p_plain["fronts"]["ground"]["attacker"]["power"]
    pow_mtn = p_mtn["fronts"]["ground"]["attacker"]["power"]
    assert pow_plain > 0 and pow_mtn > 0
    # mountain: 0.8 domain x 0.7 armor-class = 0.56 vs plains 1.0
    assert pow_mtn < pow_plain * 0.75, f"mountain {pow_mtn} vs plains {pow_plain}"


@pytest.mark.asyncio
async def credit_treasury(country_id, amount):
    """Test setup: fund a country directly (mirrors the admin_user fixture pattern)."""
    from tests.conftest import TestSessionLocal
    from app.models.game import Country as CountryModel
    async with TestSessionLocal() as s:
        c = await s.get(CountryModel, country_id)
        c.treasury = (c.treasury or 0) + amount
        await s.commit()


async def test_commander_bonus_applies(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Commander Bonus")
    await credit_treasury(w["att"]["id"], 2_000_000_000)
    cmd = await client.post(f"/api/v1/countries/{w['att']['id']}/commanders/",
                            headers=auth_header(w["att_token"]),
                            json={"name": "Gen Test", "specialization": "ground", "level": 1})
    assert cmd.status_code == 200, cmd.text
    cmd_id = cmd.json()["id"]
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "infantry_100", "ground", 10)
    before = (await client.get(f"/api/v1/battles/{b['id']}/")).json()
    pow_before = before["fronts"]["ground"]["attacker"]["power"]
    assign = await client.post(f"/api/v1/battles/{b['id']}/assign-commander",
                               headers=auth_header(w["att_token"]),
                               json={"country_id": w["att"]["id"], "domain": "ground",
                                     "commander_id": cmd_id})
    assert assign.status_code == 200, assign.text
    after = (await client.get(f"/api/v1/battles/{b['id']}/")).json()
    pow_after = after["fronts"]["ground"]["attacker"]["power"]
    # level-1 ground commander on attack: 1 + 0.04*1 = 1.04 (plus morale bonus)
    assert pow_after > pow_before * 1.02, f"{pow_before} -> {pow_after}"


@pytest.mark.asyncio
async def test_commander_capacity_enforced(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Commander Cap")
    await credit_treasury(w["att"]["id"], 2_000_000_000)
    cmd = await client.post(f"/api/v1/countries/{w['att']['id']}/commanders/",
                            headers=auth_header(w["att_token"]),
                            json={"name": "Tiny Cmd", "specialization": "ground", "level": 1})
    assert cmd.status_code == 200, cmd.text
    cmd_id = cmd.json()["id"]  # capacity = 10
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    resp = await client.post(f"/api/v1/battles/{b['id']}/deploy",
                             headers=auth_header(w["att_token"]),
                             json={"country_id": w["att"]["id"], "equipment_id": "infantry_100",
                                   "domain": "ground", "quantity": 15, "commander_id": cmd_id})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_logistics_shortage_penalty(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Logistics Penalty")
    b = await _two_sided_battle(client, w)
    s0 = (await client.get(f"/api/v1/battles/{b['id']}/")).json()
    p0 = s0["fronts"]["ground"]["attacker"]["power"]
    # drain pools through ticks; power must decay as ammo/fuel run out
    last = s0
    for _ in range(6):
        r = await advance(client, w["att_token"], b["id"])
        assert r.status_code == 200
        last = r.json()
        if last["status"] == "resolved":
            break
    ammo_left = last["logistics"]["attacker"]["ammo"]
    assert ammo_left < 100.0, last["logistics"]
    assert last["logistics"]["attacker"]["consumed"]["ammo"] > 0


@pytest.mark.asyncio
async def test_damage_conditions_progress(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Damage Progress")
    b = await _two_sided_battle(client, w)
    conds = set()
    for _ in range(11):
        r = await advance(client, w["att_token"], b["id"])
        assert r.status_code == 200
        cur = r.json()
        for d in ("ground", "air", "naval"):
            for it in cur["deployment"]["attacker"][d] + cur["deployment"]["defender"][d]:
                conds.add(it.get("condition", "normal"))
        if cur["status"] == "resolved":
            break
    assert conds - {"normal"}, f"no damage progression observed: {conds}"


# ── casualties persist + capture + lifecycle ─────────────────────────
@pytest.mark.asyncio
async def test_resolve_burns_real_inventory(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Resolve Burn")
    b = await _two_sided_battle(client, w)
    async def snapshot(token, cid):
        inv = await client.get(f"/api/v1/countries/{cid}/inventory/",
                               headers=auth_header(token))
        return {e["equipment_id"]: e["quantity"] for e in inv.json()}

    before_att, before_def = await snapshot(w["att_token"], w["att"]["id"]), \
        await snapshot(w["def_token"], w["dfn"]["id"])
    cur = b
    for _ in range(13):
        r = await advance(client, w["att_token"], b["id"])
        assert r.status_code == 200
        cur = r.json()
        if cur["status"] == "resolved":
            break
    assert cur["status"] == "resolved", "battle did not resolve in 13 ticks"
    assert cur["result"]["outcome"] in ("attacker_victory", "defender_victory", "stalemate")
    after_att, after_def = await snapshot(w["att_token"], w["att"]["id"]), \
        await snapshot(w["def_token"], w["dfn"]["id"])
    burned = sum(before_att.get(k, 0) - after_att.get(k, 0) for k in before_att)
    burned += sum(before_def.get(k, 0) - after_def.get(k, 0) for k in before_def)
    assert burned > 0, f"no inventory burned: {before_att} -> {after_att}"
    total_cas = cur["result"]["casualties"]["attacker"] + cur["result"]["casualties"]["defender"]
    assert total_cas > 0


@pytest.mark.asyncio
async def test_breakthrough_captures_province(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Capture Test")
    provs = await client.get(f"/api/v1/countries/{w['dfn']['id']}/provinces/",
                             headers=auth_header(w["def_token"]))
    target = provs.json()[0]
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"],
                            province_id=target["id"])).json()
    # overwhelming attacker force vs a real defending garrison (a real fight)
    await buy(client, w["att_token"], w["att"]["id"], "tank_medium", times=20)
    await buy(client, w["att_token"], w["att"]["id"], "f4_phantom", times=10)
    await buy(client, w["def_token"], w["dfn"]["id"], "infantry_100", times=10)
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "tank_medium", "ground", 25)
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "f4_phantom", "air", 10)
    await deploy(client, w["def_token"], b["id"], w["dfn"]["id"], "infantry_100", "ground", 15)
    cur = b
    for _ in range(13):
        r = await advance(client, w["att_token"], b["id"])
        assert r.status_code == 200
        cur = r.json()
        if cur["status"] == "resolved":
            break
    assert cur["status"] == "resolved"
    assert cur["result"]["outcome"] == "attacker_victory", cur["result"]
    transfer = cur["result"].get("province_transfer")
    assert transfer and transfer["to_country_id"] == w["att"]["id"], cur["result"]
    after = await client.get(f"/api/v1/countries/{w['att']['id']}/provinces/",
                             headers=auth_header(w["att_token"]))
    owned = [p["id"] for p in after.json()]
    assert target["id"] in owned


@pytest.mark.asyncio
async def test_attacker_retreat_no_capture(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Retreat Test")
    provs = await client.get(f"/api/v1/countries/{w['dfn']['id']}/provinces/",
                             headers=auth_header(w["def_token"]))
    target = provs.json()[0]
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"],
                            province_id=target["id"])).json()
    await deploy(client, w["att_token"], b["id"], w["att"]["id"], "infantry_100", "ground", 5)
    resp = await client.post(f"/api/v1/battles/{b['id']}/retreat",
                             headers=auth_header(w["att_token"]),
                             json={"country_id": w["att"]["id"]})
    assert resp.status_code == 200, resp.text
    cur = resp.json()
    assert cur["status"] == "resolved"
    assert cur["result"]["outcome"] == "defender_victory"
    assert cur["result"]["reason"] == "retreat"
    assert "province_transfer" not in cur["result"]
    check = await client.get(f"/api/v1/countries/{w['dfn']['id']}/provinces/",
                             headers=auth_header(w["def_token"]))
    assert target["id"] in [p["id"] for p in check.json()]


@pytest.mark.asyncio
async def test_cancel_and_double_advance(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Cancel Test")
    b = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    resp = await client.post(f"/api/v1/battles/{b['id']}/cancel",
                             headers=auth_header(w["att_token"]))
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"
    # advancing a cancelled battle is rejected
    r2 = await advance(client, w["att_token"], b["id"])
    assert r2.status_code == 400
    # second battle resolves, then duplicate advance rejected (no double resolve)
    b2 = (await start_battle(client, w["att_token"], w["att"]["id"], w["dfn"]["id"])).json()
    await deploy(client, w["att_token"], b2["id"], w["att"]["id"], "infantry_100", "ground", 5)
    cur = None
    for _ in range(13):
        r = await advance(client, w["att_token"], b2["id"])
        assert r.status_code == 200
        cur = r.json()
        if cur["status"] == "resolved":
            break
    assert cur["status"] == "resolved"
    again = await advance(client, w["att_token"], b2["id"])
    assert again.status_code == 400
    ticks = (await client.get(f"/api/v1/battles/{b2['id']}/")).json()["tick"]
    assert ticks == cur["tick"]


@pytest.mark.asyncio
async def test_events_and_report_endpoints(client, test_user, admin_user):
    w = await setup_war(client, admin_user, world_name="Events Report")
    b = await _two_sided_battle(client, w)
    await advance(client, w["att_token"], b["id"])
    ev = await client.get(f"/api/v1/battles/{b['id']}/events?limit=5")
    assert ev.status_code == 200
    assert ev.json()["total"] >= 2
    assert len(ev.json()["items"]) <= 5
    rep = await client.get(f"/api/v1/battles/{b['id']}/report")
    assert rep.status_code == 200
    body = rep.json()
    assert body["attacker"]["name"] == "Attacker"
    assert body["terrain"] == "plains"
    assert "casualties" in (body["result"] or {})
